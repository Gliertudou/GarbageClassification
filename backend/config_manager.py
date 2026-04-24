# 配置管理模块
# 处理系统配置的加载、保存和验证

import os
import json
import logging

logger = logging.getLogger(__name__)

# 基础目录配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if getattr(os.sys, 'frozen', False):
    # 打包后环境
    BASE_DIR = os.path.dirname(os.sys.executable)

# 配置文件路径
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

# 默认配置
DEFAULT_CONFIG = {
    "port": 5000,           # 服务端口
    "conf_thres": 0.25,     # 置信度阈值
    "iou_thres": 0.45,      # IOU阈值
    "model_path": "models/best.pt"  # 模型路径
}

# 配置验证规则
CONFIG_VALIDATORS = {
    "port": {
        "type": int,
        "min": 1024,
        "max": 65535,
        "error": "端口必须在 1024-65535 之间"
    },
    "conf_thres": {
        "type": float,
        "min": 0.01,
        "max": 1.0,
        "error": "置信度阈值必须在 0.01-1.0 之间"
    },
    "iou_thres": {
        "type": float,
        "min": 0.01,
        "max": 1.0,
        "error": "IOU阈值必须在 0.01-1.0 之间"
    },
    "model_path": {
        "type": str,
        "min_length": 1,
        "no_traversal": True,
        "error": "模型路径不能为空"
    }
}


def load_config():
    """加载配置
    
    Returns:
        config: 配置字典
    """
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            # 合并默认配置和保存的配置
            config = dict(DEFAULT_CONFIG)
            config.update(saved)
            logger.info(f"配置已从 {CONFIG_PATH} 加载")
            return config
        except Exception as e:
            logger.warning(f"加载配置失败，使用默认配置: {e}")
    # 使用默认配置并保存
    config = dict(DEFAULT_CONFIG)
    save_config(config)
    return config


def save_config(config):
    """保存配置
    
    Args:
        config: 配置字典
    """
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    logger.info(f"配置已保存到 {CONFIG_PATH}")


def validate_config(config):
    """验证配置
    
    Args:
        config: 配置字典
        
    Returns:
        errors: 错误列表
    """
    errors = []
    for key, rules in CONFIG_VALIDATORS.items():
        if key not in config:
            errors.append(f"缺少配置项: {key}")
            continue
        value = config[key]
        expected_type = rules["type"]
        try:
            # 类型转换
            if expected_type == int:
                value = int(value)
            elif expected_type == float:
                value = float(value)
            elif expected_type == str:
                value = str(value).strip()
            config[key] = value
        except (ValueError, TypeError):
            errors.append(f"{key}: 类型错误，期望 {expected_type.__name__}")
            continue

        # 验证范围
        if "min" in rules and value < rules["min"]:
            errors.append(f"{key}: {rules['error']}")
        if "max" in rules and value > rules["max"]:
            errors.append(f"{key}: {rules['error']}")
        if "min_length" in rules and len(value) < rules["min_length"]:
            errors.append(f"{key}: {rules['error']}")
        if "no_traversal" in rules and ".." in str(value):
            errors.append(f"{key}: 路径不能包含目录遍历字符")

    return errors


def get_effective_port(cli_port=None):
    """获取有效端口
    
    Args:
        cli_port: 命令行指定的端口
        
    Returns:
        port: 端口号
    """
    config = load_config()
    if cli_port is not None:
        return int(cli_port)
    return config.get("port", DEFAULT_CONFIG["port"])
