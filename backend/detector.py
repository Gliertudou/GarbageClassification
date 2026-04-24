# 垃圾检测核心模块
# 基于深度学习模型的垃圾识别

import os
import re
import sys
import logging
import cv2
import numpy as np
import torch
import torch.nn as nn
from collections import OrderedDict
from category_mapper import get_category, get_category_info, get_item_chinese_name

logger = logging.getLogger(__name__)


# 模型权重转换函数：将mmcls格式转换为timm格式
def _convert_mmcls_to_timm(state_dict):
    """将mmcls格式的模型权重转换为timm格式"""
    new_state = OrderedDict()
    # 下采样层映射
    downsample_map = {"0": "stem", "1": "stages.1.downsample", "2": "stages.2.downsample", "3": "stages.3.downsample"}

    for k, v in state_dict.items():
        k2 = k.replace("module.", "")

        # 处理下采样层
        m = re.match(r"backbone\.downsample_layers\.(\d+)\.(\d+)\.(.*)", k2)
        if m:
            ds_idx, sub_idx, rest = m.group(1), m.group(2), m.group(3)
            new_key = f"{downsample_map[ds_idx]}.{sub_idx}.{rest}"
            new_state[new_key] = v
            continue

        # 处理stage层
        m = re.match(r"backbone\.stages\.(\d+)\.(\d+)\.(.*)", k2)
        if m:
            stage_idx, block_idx, rest = m.group(1), m.group(2), m.group(3)
            # 替换层名称
            rest = rest.replace("depthwise_conv.", "conv_dw.")
            rest = rest.replace("pointwise_conv1.", "mlp.fc1.")
            rest = rest.replace("pointwise_conv2.", "mlp.fc2.")
            new_key = f"stages.{stage_idx}.blocks.{block_idx}.{rest}"
            new_state[new_key] = v
            continue

        # 处理归一化层
        m = re.match(r"backbone\.norm(\d+)\.(.*)", k2)
        if m:
            new_state[f"head.norm.{m.group(2)}"] = v
            continue

        # 处理分类头
        if k2.startswith("head.fc."):
            new_state[k2] = v
            continue

        # 其他层保持不变
        new_state[k2] = v

    return new_state


class GarbageDetector:
    """垃圾检测器类"""
    
    def __init__(self, model_path=None):
        """初始化垃圾检测器
        
        Args:
            model_path: 模型文件路径，如果为None则使用默认路径
        """
        if model_path is None:
            if getattr(sys, 'frozen', False):
                base = os.path.dirname(sys.executable)
            else:
                base = os.path.dirname(os.path.abspath(__file__))
            model_path = os.path.join(base, "models", "best.pt")
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"模型文件不存在: {model_path}")

        self.model_path = model_path
        self.model = None
        self.class_names = {}  # 类别名称映射
        self.device = "cuda" if torch.cuda.is_available() else "cpu"  # 设备选择
        self.num_classes = 265  # 默认类别数
        self.preprocess = self._build_preprocess()  # 构建预处理流程
        self._load_model()  # 加载模型

    @staticmethod
    def _build_preprocess():
        """构建图像预处理流程"""
        from torchvision import transforms
        return transforms.Compose([
            transforms.ToPILImage(),          # 转换为PIL图像
            transforms.Resize(256),           # 调整尺寸
            transforms.CenterCrop(224),       # 中心裁剪
            transforms.ToTensor(),            # 转换为张量
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),  # 标准化
        ])

    def _load_model(self):
        """加载模型"""
        try:
            # 安全加载模型
            checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=True)
        except Exception:
            logger.warning("weights_only加载失败，回退到不安全模式")
            checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=False)

        class_names = None
        state_dict = None

        if isinstance(checkpoint, dict):
            # 从checkpoint中提取类别信息
            if "meta" in checkpoint and isinstance(checkpoint["meta"], dict):
                meta = checkpoint["meta"]
                if "CLASSES" in meta:
                    classes = meta["CLASSES"]
                    if isinstance(classes, (list, tuple)):
                        class_names = {i: n for i, n in enumerate(classes)}
                        self.num_classes = len(classes)
                        logger.info(f"从meta.CLASSES获取类别: {self.num_classes}个")

            # 提取模型状态字典
            if "state_dict" in checkpoint:
                state_dict = checkpoint["state_dict"]
            elif "model_state_dict" in checkpoint:
                state_dict = checkpoint["model_state_dict"]

            # 尝试从其他键获取类别信息
            if class_names is None:
                for key in ["class_names", "names", "classes"]:
                    if key in checkpoint:
                        names = checkpoint[key]
                        if isinstance(names, (list, tuple)):
                            class_names = {i: n for i, n in enumerate(names)}
                            self.num_classes = len(names)
                        elif isinstance(names, dict):
                            class_names = names
                            self.num_classes = len(names)
                        break

        elif isinstance(checkpoint, OrderedDict):
            # 如果checkpoint直接是状态字典
            state_dict = checkpoint

        # 如果checkpoint是模型实例
        if state_dict is None and isinstance(checkpoint, nn.Module):
            self.model = checkpoint.to(self.device)
            self.model.eval()
            if class_names:
                self.class_names = class_names
            logger.info(f"模型加载成功(nn.Module) | 设备: {self.device}")
            return

        if state_dict is None:
            raise RuntimeError(f"无法从checkpoint中提取state_dict: {type(checkpoint)}")

        # 尝试用timm加载模型
        model = self._try_load_timm(state_dict)
        if model is None:
            # 尝试用torchvision加载模型
            model = self._try_load_torchvision(state_dict)

        if model is None:
            raise RuntimeError(f"无法加载模型: {self.model_path}")

        self.model = model.to(self.device)
        self.model.eval()

        # 设置类别名称
        if class_names:
            self.class_names = class_names
        else:
            self.class_names = {i: f"class_{i}" for i in range(self.num_classes)}

        logger.info(f"模型加载成功 | 设备: {self.device} | 类别数: {len(self.class_names)}")

    def _try_load_timm(self, state_dict):
        """尝试使用timm库加载模型"""
        try:
            import timm
            # 创建convnext_base模型
            model = timm.create_model("convnext_base", pretrained=False, num_classes=self.num_classes)
            # 转换权重格式
            converted = _convert_mmcls_to_timm(state_dict)
            # 加载权重
            result = model.load_state_dict(converted, strict=False)
            # 统计匹配情况
            missing = len(result.missing_keys)
            unexpected = len(result.unexpected_keys)
            loaded = len(converted) - unexpected
            logger.info(f"timm加载: {loaded}/{len(converted)}键匹配, 缺失{missing}, 多余{unexpected}")
            # 检查匹配率
            if unexpected > len(converted) * 0.1:
                logger.warning(f"多余键过多: {result.unexpected_keys[:5]}")
            if missing > len(converted) * 0.1:
                logger.warning(f"缺失键过多: {result.missing_keys[:5]}")
            return model
        except ImportError:
            logger.info("timm未安装，跳过")
            return None
        except Exception as e:
            logger.warning(f"timm加载失败: {e}")
            return None

    def _try_load_torchvision(self, state_dict):
        """尝试使用torchvision加载模型"""
        try:
            from torchvision.models import convnext_base
            # 创建模型
            model = convnext_base(weights=None)
            # 修改分类头
            model.classifier[2] = nn.Linear(model.classifier[2].in_features, self.num_classes)
            # 转换权重格式
            converted = self._convert_keys_to_torchvision(state_dict)
            # 加载权重
            result = model.load_state_dict(converted, strict=False)
            # 统计匹配情况
            missing = len(result.missing_keys)
            unexpected = len(result.unexpected_keys)
            loaded = len(converted) - unexpected
            logger.info(f"torchvision加载: {loaded}/{len(converted)}键匹配, 缺失{missing}, 多余{unexpected}")
            # 检查匹配率
            if unexpected > len(converted) * 0.5:
                logger.warning("torchvision键名匹配率过低，放弃")
                return None
            return model
        except Exception as e:
            logger.warning(f"torchvision加载失败: {e}")
            return None

    def _convert_keys_to_torchvision(self, state_dict):
        """将权重键转换为torchvision格式"""
        new_state = OrderedDict()
        # 下采样层映射
        ds_map = {"0": "features.0.0", "1": "features.1.0", "2": "features.3.0", "3": "features.5.0"}
        # stage层映射
        stage_map = {"0": "features.1.block", "1": "features.3.block", "2": "features.5.block", "3": "features.7.block"}

        for k, v in state_dict.items():
            k2 = k.replace("module.", "")

            # 处理下采样层
            m = re.match(r"backbone\.downsample_layers\.(\d+)\.(\d+)\.(.*)", k2)
            if m:
                ds_idx, sub_idx, rest = m.group(1), m.group(2), m.group(3)
                new_key = f"{ds_map[ds_idx]}.{sub_idx}.{rest}"
                new_state[new_key] = v
                continue

            # 处理stage层
            m = re.match(r"backbone\.stages\.(\d+)\.(\d+)\.(.*)", k2)
            if m:
                stage_idx, block_idx, rest = m.group(1), m.group(2), m.group(3)
                # 替换层名称
                rest = rest.replace("depthwise_conv.", "conv_dw.")
                rest = rest.replace("pointwise_conv1.", "mlp.fc1.")
                rest = rest.replace("pointwise_conv2.", "mlp.fc2.")
                new_key = f"{stage_map[stage_idx]}.{block_idx}.{rest}"
                new_state[new_key] = v
                continue

            # 处理归一化层
            m = re.match(r"backbone\.norm(\d+)\.(.*)", k2)
            if m:
                new_state[f"features.7.block.2.norm.{m.group(2)}"] = v
                continue

            # 处理分类头
            if k2.startswith("head.fc."):
                new_state[f"classifier.2.{k2[8: ]}"] = v
                continue

            # 其他层保持不变
            new_state[k2] = v

        return new_state

    def detect(self, image_input, conf_thres=0.25, iou_thres=0.45):
        """检测图像中的垃圾
        
        Args:
            image_input: 图像输入，可以是numpy数组或字节数据
            conf_thres: 置信度阈值
            iou_thres: IOU阈值（当前未使用）
            
        Returns:
            检测结果字典
        """
        if isinstance(image_input, np.ndarray):
            img = image_input
        else:
            # 从字节数据解码图像
            nparr = np.frombuffer(image_input, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return {"error": "无法解析图片", "detections": []}

        return self._classify(img, conf_thres)

    def _classify(self, img, conf_thres):
        """对图像进行分类
        
        Args:
            img: 图像数组
            conf_thres: 置信度阈值
            
        Returns:
            分类结果
        """
        # 转换颜色空间
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        # 预处理
        input_tensor = self.preprocess(rgb_img)
        input_batch = input_tensor.unsqueeze(0).to(self.device)

        try:
            with torch.no_grad():
                # 模型推理
                output = self.model(input_batch)
                if isinstance(output, (list, tuple)):
                    output = output[0]
        except RuntimeError as e:
            # 处理GPU内存不足
            if "out of memory" in str(e):
                torch.cuda.empty_cache()
                return {"error": "GPU内存不足", "detections": []}
            raise

        # 计算概率
        probabilities = torch.nn.functional.softmax(output, dim=1)[0]
        # 获取前5个预测结果
        top5_prob, top5_idx = torch.topk(probabilities, 5)

        detections = []
        for prob, idx in zip(top5_prob.cpu().numpy(), top5_idx.cpu().numpy()):
            if float(prob) < conf_thres:
                continue
            # 获取类别名称
            class_name = self.class_names.get(int(idx), f"class_{idx}")
            # 获取分类信息
            category_key = get_category(class_name)

            detections.append({
                "bbox": None,  # 分类任务无边界框
                "confidence": float(prob),
                "class_id": int(idx),
                "class_name": class_name,
                "class_name_zh": get_item_chinese_name(class_name),
                "category": category_key,
                "category_info": get_category_info(category_key)
            })

        return self._build_result(detections)

    def _build_result(self, detections):
        """构建检测结果
        
        Args:
            detections: 检测列表
            
        Returns:
            结构化的检测结果
        """
        category_summary = {}
        for det in detections:
            cat = det["category"]
            if cat not in category_summary:
                category_summary[cat] = {
                    **det["category_info"],
                    "count": 0,
                    "items": []
                }
            category_summary[cat]["count"] += 1
            category_summary[cat]["items"].append({
                "name": det["class_name"],
                "name_zh": det["class_name_zh"],
                "confidence": det["confidence"]
            })

        return {
            "detections": detections,
            "category_summary": category_summary,
            "total_count": len(detections)
        }
