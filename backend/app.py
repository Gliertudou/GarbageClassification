# 智能垃圾分类检测系统后端
# 基于Flask和深度学习模型的垃圾识别服务

import os
import sys
import time
import base64
import logging
import tempfile
import threading
import subprocess
import argparse
import cv2
import numpy as np
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from detector import GarbageDetector
from category_mapper import CATEGORY_MAPPING, get_category_info
from config_manager import load_config, save_config, validate_config, get_effective_port

# 基础目录配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, 'frozen', False):
    # 打包后环境
    BASE_DIR = os.path.dirname(sys.executable)
    INTERNAL_DIR = os.path.join(os.path.dirname(sys.executable), '_internal')
else:
    # 开发环境
    INTERNAL_DIR = BASE_DIR
FRONTEND_DIR = os.path.join(INTERNAL_DIR, "frontend")

# Flask应用初始化
app = Flask(__name__, static_folder=FRONTEND_DIR)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 最大文件大小100MB

# 跨域配置
CORS(app, origins=["http://localhost:*", "http://127.0.0.1:*"])

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# 加载配置
current_config = load_config()

# 模型配置
MODEL_PATH = os.environ.get("MODEL_PATH", os.path.join(BASE_DIR, current_config.get("model_path", "models/best.pt")))
CONF_THRES = float(os.environ.get("CONF_THRES", str(current_config.get("conf_thres", 0.25))))
IOU_THRES = float(os.environ.get("IOU_THRES", str(current_config.get("iou_thres", 0.45))))

# 检测器实例（懒加载）
detector = None
_detector_lock = threading.Lock()

# 常量定义
MAX_BASE64_LENGTH = 50 * 1024 * 1024  # 最大base64数据大小
MAX_BATCH_FILES = 20  # 批量检测最大文件数
ALLOWED_IMAGE_TYPES = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}  # 支持的图片格式


# 获取检测器实例（单例模式）
def get_detector():
    """获取垃圾检测器实例，采用懒加载模式"""
    global detector
    if detector is None:
        with _detector_lock:
            if detector is None:
                logger.info(f"加载模型: {MODEL_PATH}")
                detector = GarbageDetector(MODEL_PATH)
                logger.info("模型加载完成")
    return detector


# 检测器依赖装饰器
def require_detector(f):
    """装饰器：确保检测器已加载"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        try:
            det = get_detector()
        except FileNotFoundError as e:
            return jsonify({"error": str(e)}), 404
        except RuntimeError as e:
            return jsonify({"error": str(e)}), 500
        return f(det, *args, **kwargs)
    return wrapper


# 获取检测参数
def _get_detection_params():
    """从请求中获取检测参数（置信度和IOU阈值）"""
    try:
        conf = float(request.args.get("conf", CONF_THRES))
        iou = float(request.args.get("iou", IOU_THRES))
    except (ValueError, TypeError):
        raise ValueError("conf/iou参数必须为数字")
    # 限制参数范围
    conf = max(0.01, min(1.0, conf))
    iou = max(0.01, min(1.0, iou))
    return conf, iou


# 请求日志记录
@app.before_request
def log_request():
    """记录请求开始时间"""
    request._start_time = time.time()


# 响应日志记录
@app.after_request
def log_response(response):
    """记录请求处理时间和状态"""
    duration = time.time() - getattr(request, '_start_time', time.time())
    logger.info(f"{request.method} {request.path} -> {response.status_code} ({duration:.3f}s)")
    return response


# 全局异常处理
@app.errorhandler(Exception)
def handle_exception(e):
    """处理未捕获的异常"""
    logger.error(f"未处理异常: {e}", exc_info=True)
    return jsonify({"error": "服务器内部错误"}), 500


# 文件大小超限处理
@app.errorhandler(413)
def handle_large_file(e):
    """处理文件大小超过限制的情况"""
    return jsonify({"error": "文件大小超过限制(最大100MB)"}), 413


# 健康检查接口
@app.route("/api/health", methods=["GET"])
def health():
    """健康检查接口"""
    return jsonify({
        "status": "ok",
        "model_loaded": detector is not None,
        "model_path": MODEL_PATH if detector else None
    })


# 获取配置接口
@app.route("/api/config", methods=["GET"])
def get_config():
    """获取系统配置"""
    config = load_config()
    return jsonify(config)


# 更新配置接口
@app.route("/api/config", methods=["POST"])
def update_config():
    """更新系统配置"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    # 加载当前配置
    config = load_config()
    # 更新配置项
    for key in data:
        if key in config:
            config[key] = data[key]

    # 验证配置
    errors = validate_config(config)
    if errors:
        return jsonify({"error": "配置校验失败", "details": errors}), 400

    # 保存配置
    save_config(config)

    # 更新全局配置变量
    global MODEL_PATH, CONF_THRES, IOU_THRES
    MODEL_PATH = os.path.join(BASE_DIR, config.get("model_path", "models/best.pt"))
    CONF_THRES = float(config.get("conf_thres", 0.25))
    IOU_THRES = float(config.get("iou_thres", 0.45))

    return jsonify({"message": "配置已保存", "config": config})


# 重启服务器接口
@app.route("/api/restart", methods=["POST"])
def restart_server():
    """重启后端服务"""
    def do_restart():
        """后台重启服务"""
        time.sleep(1)
        python = sys.executable
        script = os.path.abspath(__file__)
        env = os.environ.copy()
        env["RESTARTED_BY_CONFIG"] = "1"
        subprocess.Popen([python, script], env=env, cwd=os.path.dirname(script))
        os._exit(0)

    # 启动后台线程执行重启
    threading.Thread(target=do_restart, daemon=True).start()
    return jsonify({"message": "后端正在重启..."})


# 获取分类信息接口
@app.route("/api/categories", methods=["GET"])
def get_categories():
    """获取垃圾分类信息"""
    return jsonify(CATEGORY_MAPPING)


# 图片检测接口
@app.route("/api/detect", methods=["POST"])
@require_detector
def detect(det):
    """单张图片检测接口"""
    image_data = None

    # 处理文件上传
    if "file" in request.files:
        file = request.files["file"]
        _, ext = os.path.splitext(file.filename.lower()) if file.filename else ('', '')
        if ext and ext not in ALLOWED_IMAGE_TYPES:
            return jsonify({"error": f"不支持的图片格式: {ext}"}), 400
        image_data = file.read()
    # 处理base64编码图片
    elif request.is_json:
        data = request.get_json()
        if "image" in data:
            b64 = data["image"]
            if len(b64) > MAX_BASE64_LENGTH:
                return jsonify({"error": "图片数据过大"}), 400
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            try:
                image_data = base64.b64decode(b64)
            except Exception:
                return jsonify({"error": "base64解码失败"}), 400
    else:
        return jsonify({"error": "请上传图片文件或提供base64编码图片"}), 400

    if not image_data:
        return jsonify({"error": "图片数据为空"}), 400

    # 获取检测参数
    try:
        conf, iou = _get_detection_params()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    # 执行检测
    try:
        result = det.detect(image_data, conf_thres=conf, iou_thres=iou)
    except Exception as e:
        logger.error(f"检测失败: {e}", exc_info=True)
        return jsonify({"error": "检测失败"}), 500

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


# Base64图片检测接口
@app.route("/api/detect_base64", methods=["POST"])
@require_detector
def detect_base64(det):
    """Base64编码图片检测接口"""
    data = request.get_json()
    if not data or "image" not in data:
        return jsonify({"error": "请提供base64编码图片"}), 400

    b64 = data["image"]
    if len(b64) > MAX_BASE64_LENGTH:
        return jsonify({"error": "图片数据过大"}), 400
    if "," in b64:
        b64 = b64.split(",", 1)[1]

    try:
        image_data = base64.b64decode(b64)
    except Exception:
        return jsonify({"error": "base64解码失败"}), 400

    try:
        conf = float(data.get("conf", CONF_THRES))
        iou = float(data.get("iou", IOU_THRES))
        conf = max(0.01, min(1.0, conf))
        iou = max(0.01, min(1.0, iou))
    except (ValueError, TypeError):
        return jsonify({"error": "conf/iou参数必须为数字"}), 400

    try:
        result = det.detect(image_data, conf_thres=conf, iou_thres=iou)
    except Exception as e:
        logger.error(f"检测失败: {e}", exc_info=True)
        return jsonify({"error": "检测失败"}), 500

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


# 批量图片检测接口
@app.route("/api/detect_batch", methods=["POST"])
@require_detector
def detect_batch(det):
    """批量图片检测接口"""
    files = request.files.getlist("files[]")
    if not files or all(f.filename == "" for f in files):
        return jsonify({"error": "请上传至少一张图片"}), 400

    if len(files) > MAX_BATCH_FILES:
        return jsonify({"error": f"最多支持{MAX_BATCH_FILES}张图片"}), 400

    try:
        conf, iou = _get_detection_params()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    results = []
    total_count = 0
    category_summary = {}
    success_count = 0
    fail_count = 0

    # 处理每个文件
    for idx, file in enumerate(files):
        if file.filename == "":
            continue

        filename = file.filename
        try:
            image_data = file.read()
            if not image_data:
                results.append({"filename": filename, "index": idx, "error": "文件数据为空"})
                fail_count += 1
                continue

            # 执行检测
            result = det.detect(image_data, conf_thres=conf, iou_thres=iou)

            if "error" in result:
                results.append({"filename": filename, "index": idx, "error": result["error"]})
                fail_count += 1
                continue

            item_count = result.get("total_count", 0)
            total_count += item_count
            success_count += 1

            # 统计分类信息
            for d in result.get("detections", []):
                cat = d["category"]
                if cat not in category_summary:
                    info = d.get("category_info", get_category_info(cat))
                    category_summary[cat] = {**info, "count": 0}
                category_summary[cat]["count"] += 1

            results.append({
                "filename": filename,
                "index": idx,
                "total_count": item_count,
                "detections": result.get("detections", []),
                "category_summary": result.get("category_summary", {})
            })

        except Exception as e:
            logger.warning(f"批量检测 - 文件 {filename} 失败: {e}")
            results.append({"filename": filename, "index": idx, "error": str(e)})
            fail_count += 1

    logger.info(f"批量检测完成: {success_count}成功, {fail_count}失败, 共{total_count}项")

    return jsonify({
        "total_files": len(results),
        "success_count": success_count,
        "fail_count": fail_count,
        "total_count": total_count,
        "category_summary": category_summary,
        "results": results
    })


# 视频检测接口
@app.route("/api/detect_video", methods=["POST"])
@require_detector
def detect_video(det):
    """视频检测接口"""
    if "file" not in request.files:
        return jsonify({"error": "请上传视频文件"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "未选择文件"}), 400

    # 支持的视频格式
    allowed_ext = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".webm"}
    _, ext = os.path.splitext(file.filename.lower())
    if ext not in allowed_ext:
        return jsonify({"error": f"不支持的视频格式: {ext}，支持: {', '.join(allowed_ext)}"}), 400

    # 采样间隔参数
    try:
        sample_interval = int(request.args.get("sample_interval", 30))
        sample_interval = max(1, min(1000, sample_interval))
    except (ValueError, TypeError):
        sample_interval = 30

    # 获取检测参数
    try:
        conf, iou = _get_detection_params()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    tmp_path = None
    try:
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp_path = tmp.name
            file.save(tmp)

        # 打开视频
        cap = cv2.VideoCapture(tmp_path)
        try:
            if not cap.isOpened():
                return jsonify({"error": "无法打开视频文件，文件可能已损坏"}), 400

            # 获取视频信息
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            duration = total_frames / fps if fps > 0 else 0

            logger.info(f"视频检测开始: {file.filename}, 总帧数={total_frames}, FPS={fps:.1f}, 采样间隔={sample_interval}")

            timeline = []
            category_summary = {}
            all_detections = []
            frame_idx = 0
            sampled_count = 0

            # 处理视频帧
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # 按间隔采样
                if frame_idx % sample_interval == 0:
                    sampled_count += 1

                    try:
                        # 检测当前帧
                        result = det.detect(frame, conf_thres=conf, iou_thres=iou)
                    except Exception as e:
                        logger.warning(f"帧 {frame_idx} 检测失败: {e}")
                        frame_idx += 1
                        continue

                    timestamp = frame_idx / fps if fps > 0 else 0

                    frame_detections = []
                    for d in result.get("detections", []):
                        det_item = {
                            "class_name": d["class_name"],
                            "class_name_zh": d.get("class_name_zh", d["class_name"]),
                            "confidence": d["confidence"],
                            "category": d["category"],
                            "category_info": d.get("category_info", get_category_info(d["category"]))
                        }
                        frame_detections.append(det_item)
                        all_detections.append(det_item)

                        # 统计分类信息
                        cat = d["category"]
                        if cat not in category_summary:
                            info = d.get("category_info", get_category_info(cat))
                            category_summary[cat] = {**info, "count": 0, "items": []}
                        category_summary[cat]["count"] += 1
                        category_summary[cat]["items"].append({
                            "name": d["class_name"],
                            "name_zh": d.get("class_name_zh", d["class_name"]),
                            "confidence": d["confidence"],
                            "frame": frame_idx,
                            "timestamp": round(timestamp, 2)
                        })

                    # 添加到时间线
                    if frame_detections:
                        timeline.append({
                            "frame": frame_idx,
                            "timestamp": round(timestamp, 2),
                            "time_str": _format_timestamp(timestamp),
                            "detections": frame_detections
                        })

                frame_idx += 1
        finally:
            cap.release()

        logger.info(f"视频检测完成: 采样{sampled_count}帧, 检测到{len(all_detections)}项")

        return jsonify({
            "total_frames": total_frames,
            "sampled_frames": sampled_count,
            "sample_interval": sample_interval,
            "fps": round(fps, 1),
            "duration": round(duration, 2),
            "duration_str": _format_timestamp(duration),
            "total_count": len(all_detections),
            "category_summary": category_summary,
            "timeline": timeline
        })

    except Exception as e:
        logger.error(f"视频检测失败: {e}", exc_info=True)
        return jsonify({"error": "视频检测失败"}), 500
    finally:
        # 清理临时文件
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


# RTSP流管理
_rtsp_streams = {}  # 存储活跃的RTSP流
_rtsp_lock = threading.Lock()  # 线程锁


# RTSP流清理函数
def _rtsp_cleanup(stream_id):
    """清理RTSP流资源"""
    time.sleep(30)
    with _rtsp_lock:
        if stream_id in _rtsp_streams:
            cap = _rtsp_streams.pop(stream_id)
            try:
                cap.release()
            except Exception:
                pass


# RTSP流获取接口
@app.route("/api/rtsp/stream", methods=["GET"])
def rtsp_stream():
    """获取RTSP流"""
    url = request.args.get("url", "").strip()
    if not url:
        return jsonify({"error": "请提供RTSP地址"}), 400

    if not url.startswith(("rtsp://", "rtsps://", "http://", "https://")):
        return jsonify({"error": "仅支持RTSP/HTTP协议地址"}), 400

    logger.info(f"RTSP流请求: {url[:50]}...")

    def generate():
        """生成MJPEG流"""
        cap = cv2.VideoCapture(url)
        if not cap.isOpened():
            yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + b'\r\n'
            return

        stream_id = id(cap)
        with _rtsp_lock:
            _rtsp_streams[stream_id] = cap

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    logger.warning("RTSP流读取失败，尝试重连...")
                    cap.release()
                    time.sleep(1)
                    cap = cv2.VideoCapture(url)
                    if not cap.isOpened():
                        break
                    with _rtsp_lock:
                        _rtsp_streams[stream_id] = cap
                    continue

                # 编码为JPEG
                _, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                frame_bytes = buf.tobytes()
                yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        finally:
            # 清理资源
            with _rtsp_lock:
                _rtsp_streams.pop(stream_id, None)
            cap.release()

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')


# RTSP流检测接口
@app.route("/api/rtsp/detect", methods=["POST"])
@require_detector
def rtsp_detect(det):
    """RTSP流单帧检测接口"""
    data = request.get_json()
    if not data or "url" not in data:
        return jsonify({"error": "请提供RTSP地址"}), 400

    url = data["url"].strip()
    if not url.startswith(("rtsp://", "rtsps://", "http://", "https://")):
        return jsonify({"error": "仅支持RTSP/HTTP协议地址"}), 400

    try:
        conf = float(data.get("conf", CONF_THRES))
        iou = float(data.get("iou", IOU_THRES))
        conf = max(0.01, min(1.0, conf))
        iou = max(0.01, min(1.0, iou))
    except (ValueError, TypeError):
        return jsonify({"error": "conf/iou参数必须为数字"}), 400

    cap = cv2.VideoCapture(url)
    try:
        if not cap.isOpened():
            return jsonify({"error": "无法连接RTSP流，请检查地址和网络"}), 400

        ret, frame = cap.read()
        if not ret or frame is None:
            return jsonify({"error": "无法读取RTSP流帧数据"}), 400

        # 执行检测
        result = det.detect(frame, conf_thres=conf, iou_thres=iou)
    finally:
        cap.release()

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


# 时间戳格式化函数
def _format_timestamp(seconds):
    """将秒数格式化为时间戳字符串"""
    m = int(seconds) // 60
    s = int(seconds) % 60
    ms = int((seconds % 1) * 100)
    return f"{m:02d}:{s:02d}.{ms:02d}"


# 前端文件服务
@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve_frontend(path):
    """提供前端静态文件"""
    if path:
        # 安全路径检查
        safe_path = os.path.normpath(os.path.join(FRONTEND_DIR, path))
        if not safe_path.startswith(os.path.normpath(FRONTEND_DIR)):
            return jsonify({"error": "非法路径"}), 403
        if os.path.exists(safe_path):
            return send_from_directory(FRONTEND_DIR, path)
    # 默认返回index.html
    return send_from_directory(FRONTEND_DIR, "index.html")


# 主函数
if __name__ == "__main__":
    # 命令行参数解析
    parser = argparse.ArgumentParser(description="智能垃圾分类检测系统")
    parser.add_argument("--port", type=int, default=None, help="服务端口")
    args = parser.parse_args()

    # 获取有效端口
    port = get_effective_port(cli_port=args.port)

    # 启动信息
    logger.info("=" * 50)
    logger.info("  智能垃圾分类检测系统")
    logger.info("  基于ConvNeXt-Base深度学习模型")
    logger.info("=" * 50)
    logger.info("启动服务...")

    # 模型预热
    try:
        get_detector()
        # 生成测试图像
        dummy = np.zeros((640, 640, 3), dtype=np.uint8)
        _, buf = cv2.imencode('.jpg', dummy)
        # 执行一次检测以预热模型
        detector.detect(buf.tobytes(), conf_thres=0.5)
        logger.info("模型预热完成")
    except FileNotFoundError as e:
        logger.warning(f"模型未加载: {e}")
        logger.warning("请将模型文件放置到 models/best.pt")
    except Exception as e:
        logger.warning(f"模型预热失败: {e}")

    # 启动服务
    logger.info(f"访问地址: http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
