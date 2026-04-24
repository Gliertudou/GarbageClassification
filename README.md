# ♻️ 智能垃圾分类检测系统

基于 **ConvNeXt-Base** 深度学习模型的智能垃圾分类系统，支持 200+ 种垃圾物品识别，自动归类为四大类：厨余垃圾、可回收物、有害垃圾、其他垃圾。

## ✨ 功能特性

- 🖼️ **图片检测** — 上传图片或拖拽识别，支持 JPG/PNG/BMP/WebP
- 📷 **摄像头拍照** — 打开本地摄像头实时拍照检测
- 🎬 **视频检测** — 上传视频文件，按帧采样批量检测，生成时间线报告
- 📹 **实时监测** — 本地摄像头 / RTSP 网络摄像头实时检测
- 📂 **批量检测** — 最多 20 张图片同时检测，带进度展示
- 📊 **报告导出** — 支持导出 Excel / PDF 检测报告
- 🌙 **主题切换** — 深色 / 浅色 / 跟随系统三种主题
- ⚙️ **系统设置** — 在线配置参数、健康检查、重启服务

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
│         Vue 3 + Vite + Vue Router               │
│   Axios · html2canvas · jsPDF · SheetJS         │
└────────────────────┬────────────────────────────┘
                     │ HTTP / API
┌────────────────────▼────────────────────────────┐
│                   Backend                        │
│            Flask + Flask-CORS                    │
│         OpenCV · NumPy · Pillow                  │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│              Deep Learning                       │
│    ConvNeXt-Base (timm / torchvision)            │
│              PyTorch · CUDA                      │
└─────────────────────────────────────────────────┘
```

## 📁 项目结构

```
├── backend/                  # 后端
│   ├── app.py                # Flask 主应用（API 路由）
│   ├── detector.py           # 垃圾检测核心模块
│   ├── category_mapper.py    # 垃圾分类映射
│   ├── config_manager.py     # 配置管理
│   ├── config.json           # 运行时配置
│   ├── requirements.txt      # Python 依赖
│   └── models/               # 模型文件目录
│       └── .gitkeep
├── frontend/                 # 前端
│   ├── src/
│   │   ├── App.vue           # 根组件
│   │   ├── main.js           # 入口文件
│   │   ├── router.js         # 路由配置
│   │   ├── api.js            # API 通信
│   │   ├── theme.js          # 主题管理
│   │   ├── exportUtils.js    # 导出工具
│   │   └── components/       # 组件目录
│   ├── package.json
│   └── vite.config.js
├── start.bat                 # Windows 一键启动脚本
└── .gitignore
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Node.js 18+
- CUDA（可选，GPU 加速）

### 1. 准备模型文件

将训练好的 ConvNeXt-Base 模型文件放置到：

```
backend/models/best.pt
```

> ⚠️ 模型文件需自行训练或获取，不包含在本仓库中。

### 2. 一键启动（Windows）

```batch
start.bat
```

脚本将自动检查环境、安装依赖、启动服务。

### 3. 手动启动

```bash
# 安装后端依赖
cd backend
pip install -r requirements.txt

# 安装前端依赖
cd ../frontend
npm install

# 构建前端（生产模式）
npm run build

# 将构建产物复制到后端目录
xcopy /E /I dist ../backend/frontend

# 启动后端服务
cd ../backend
python app.py
```

### 4. 开发模式

```bash
# 终端1：启动后端
cd backend
python app.py

# 终端2：启动前端开发服务器
cd frontend
npm run dev
```

- 前端开发服务器：http://localhost:3000
- 后端 API 服务：http://localhost:5000

## 📡 API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/config` | GET | 获取配置 |
| `/api/config` | POST | 更新配置 |
| `/api/restart` | POST | 重启后端 |
| `/api/categories` | GET | 获取分类信息 |
| `/api/detect` | POST | 图片检测 |
| `/api/detect_base64` | POST | Base64 图片检测 |
| `/api/detect_batch` | POST | 批量检测（≤20张） |
| `/api/detect_video` | POST | 视频检测 |
| `/api/rtsp/stream` | GET | RTSP 流预览 |
| `/api/rtsp/detect` | POST | RTSP 单帧检测 |

## 🗑️ 垃圾分类体系

| 分类 | 图标 | 颜色 | 说明 |
|------|------|------|------|
| 厨余垃圾 | 🍃 | 🟢 | 食材废料、剩饭剩菜、过期食品、瓜皮果核等 |
| 可回收物 | ♻️ | 🟢 | 适宜回收利用和资源化利用的生活废弃物 |
| 有害垃圾 | ☠️ | 🔴 | 对人体健康或自然环境造成危害的废弃物 |
| 其他垃圾 | 🗑️ | ⚪ | 除以上三类外的其他生活废弃物 |

## ⚙️ 配置说明

配置文件：`backend/config.json`

```json
{
  "port": 5000,
  "conf_thres": 0.25,
  "iou_thres": 0.45,
  "model_path": "models/best.pt"
}
```

| 参数 | 默认值 | 范围 | 说明 |
|------|--------|------|------|
| port | 5000 | 1024-65535 | 服务端口 |
| conf_thres | 0.25 | 0.01-1.0 | 置信度阈值 |
| iou_thres | 0.45 | 0.01-1.0 | IOU 阈值 |
| model_path | models/best.pt | — | 模型相对路径 |

## 📄 License

MIT License
