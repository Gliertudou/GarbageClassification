// API通信模块
// 处理前端与后端的所有HTTP通信

import axios from 'axios'

// 创建axios实例
const api = axios.create({
    baseURL: '/api',  // API基础路径
    timeout: 30000    // 请求超时时间（30秒）
})

// 响应拦截器
api.interceptors.response.use(
    response => response,
    error => {
        if (error.code === 'ECONNABORTED') {
            error.message = '请求超时，请检查网络连接'
        } else if (!error.response) {
            error.message = '无法连接到服务器，请检查后端服务是否运行'
        }
        return Promise.reject(error)
    }
)

// 重试请求函数
async function retryRequest(fn, maxRetries = 2) {
    // 重试请求函数
    // 
    // Args:
    //     fn: 请求函数
    //     maxRetries: 最大重试次数
    //     
    // Returns:
    //     请求结果
    let lastError
    for (let i = 0; i <= maxRetries; i++) {
        try {
            return await fn()
        } catch (e) {
            lastError = e
            if (i < maxRetries && (!e.response || e.response.status >= 500)) {
                // 服务器错误时重试
                await new Promise(r => setTimeout(r, 1000 * (i + 1)))
                continue
            }
            break
        }
    }
    throw lastError
}

// 检测图片
export async function detectImage(file) {
    // 检测图片中的垃圾
    // 
    // Args:
    //     file: 图片文件
    //     
    // Returns:
    //     检测结果
    return retryRequest(async () => {
        const formData = new FormData()
        formData.append('file', file)
        const res = await api.post('/detect', formData)
        return res.data
    })
}

// 检测Base64编码的图片
export async function detectBase64(base64Data, conf = 0.25, iou = 0.45) {
    // 检测Base64编码的图片
    // 
    // Args:
    //     base64Data: Base64编码的图片数据
    //     conf: 置信度阈值
    //     iou: IOU阈值
    //     
    // Returns:
    //     检测结果
    return retryRequest(async () => {
        const res = await api.post('/detect_base64', { image: base64Data, conf, iou })
        return res.data
    })
}

// 检测视频文件
export async function detectVideoFile(file, sampleInterval = 30) {
    // 检测视频文件中的垃圾
    // 
    // Args:
    //     file: 视频文件
    //     sampleInterval: 采样间隔（帧）
    //     
    // Returns:
    //     检测结果
    return retryRequest(async () => {
        const formData = new FormData()
        formData.append('file', file)
        const res = await api.post(`/detect_video?sample_interval=${sampleInterval}`, formData, {
            timeout: 300000  // 视频检测超时时间（5分钟）
        })
        return res.data
    })
}

// 批量检测图片
export async function detectBatch(files) {
    // 批量检测图片
    // 
    // Args:
    //     files: 图片文件数组
    //     
    // Returns:
    //     检测结果
    return retryRequest(async () => {
        const formData = new FormData()
        for (const file of files) {
            formData.append('files[]', file)
        }
        const res = await api.post('/detect_batch', formData, {
            timeout: 600000  // 批量检测超时时间（10分钟）
        })
        return res.data
    })
}

// 检查健康状态
export async function checkHealth() {
    // 检查后端服务健康状态
    // 
    // Returns:
    //     健康状态
    const res = await api.get('/health')
    return res.data
}

// 获取配置
export async function getConfig() {
    // 获取系统配置
    // 
    // Returns:
    //     配置信息
    const res = await api.get('/config')
    return res.data
}

// 更新配置
export async function updateConfig(config) {
    // 更新系统配置
    // 
    // Args:
    //     config: 配置对象
    //     
    // Returns:
    //     更新结果
    const res = await api.post('/config', config)
    return res.data
}

// 重启后端服务
export async function restartBackend() {
    // 重启后端服务
    // 
    // Returns:
    //     重启结果
    const res = await api.post('/restart')
    return res.data
}

// 获取RTSP流URL
export function getRtspStreamUrl(rtspUrl) {
    // 获取RTSP流的URL
    // 
    // Args:
    //     rtspUrl: RTSP地址
    //     
    // Returns:
    //     流URL
    return `/api/rtsp/stream?url=${encodeURIComponent(rtspUrl)}`
}

// 检测RTSP流
export async function detectRtsp(rtspUrl, conf = 0.25, iou = 0.45) {
    // 检测RTSP流中的垃圾
    // 
    // Args:
    //     rtspUrl: RTSP地址
    //     conf: 置信度阈值
    //     iou: IOU阈值
    //     
    // Returns:
    //     检测结果
    const res = await api.post('/rtsp/detect', { url: rtspUrl, conf, iou })
    return res.data
}
