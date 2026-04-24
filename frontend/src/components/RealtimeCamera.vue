<template>
  <div class="realtime-card">
    <div class="icon">📹</div>
    <h3>实时监测</h3>
    <p>摄像头实时垃圾检测</p>
    <button class="btn realtime-btn" @click="openRealtime" :disabled="loading">
      {{ loading ? '启动中...' : isActive ? '监测中' : '开始监测' }}
    </button>

    <Teleport to="body">
      <div class="realtime-modal" v-if="showModal">
        <div class="modal-overlay" @click="closeRealtime"></div>
        <div class="modal-content">
          <div class="modal-header">
            <h3>📹 实时监测</h3>
            <div class="status-indicator" :class="{ active: isActive }">
              {{ isActive ? '● 监测中' : '○ 已停止' }}
            </div>
            <button class="close-btn" @click="closeRealtime">✕</button>
          </div>

          <div class="source-switch">
            <button class="source-btn" :class="{ active: cameraMode === 'local' }" @click="switchMode('local')">
              📷 本地摄像头
            </button>
            <button class="source-btn" :class="{ active: cameraMode === 'rtsp' }" @click="switchMode('rtsp')">
              🌐 网络摄像头
            </button>
          </div>

          <div class="rtsp-input" v-if="cameraMode === 'rtsp' && !streamActive">
            <div class="rtsp-row">
              <input
                ref="rtspInput"
                v-model="rtspUrl"
                type="text"
                placeholder="rtsp://admin:password@192.168.1.100:554/stream"
                class="rtsp-field"
                @keyup.enter="connectRtsp"
              />
              <button class="btn connect-btn" @click="connectRtsp" :disabled="!rtspUrl.trim() || loading">
                {{ loading ? '连接中...' : '🔗 连接' }}
              </button>
            </div>
            <div class="rtsp-presets">
              <span class="preset-label">常用格式：</span>
              <button class="preset-btn" @click="setPreset('rtsp://admin:admin@{ip}:554/stream1')">海康</button>
              <button class="preset-btn" @click="setPreset('rtsp://admin:admin@{ip}:554/cam/realmonitor?channel=1&subtype=0')">大华</button>
              <button class="preset-btn" @click="setPreset('http://{ip}:8080/video')">IP摄像头</button>
            </div>
          </div>

          <div class="video-container">
            <video v-if="cameraMode === 'local'" ref="video" autoplay playsinline muted></video>
            <img v-if="cameraMode === 'rtsp' && streamActive" :src="mjpegSrc" alt="RTSP Stream" class="rtsp-image" />
            <canvas ref="overlay" class="detection-overlay"></canvas>
            <canvas ref="canvas" style="display:none"></canvas>

            <div class="video-placeholder" v-if="!streamActive">
              <div class="spinner"></div>
              <p>{{ cameraMode === 'rtsp' ? '请输入RTSP地址并连接' : '正在启动摄像头...' }}</p>
            </div>

            <div class="detection-info" v-if="isActive && lastDetection">
              <span class="category-badge" :style="{ backgroundColor: getCategoryColor(lastDetection.category) }">
                {{ lastDetection.category }}
              </span>
              <span class="confidence">{{ (lastDetection.confidence * 100).toFixed(1) }}%</span>
            </div>
          </div>

          <div class="stats-bar" v-if="streamActive">
            <div class="stat-item">
              <span class="stat-label">检测帧数</span>
              <span class="stat-value">{{ frameCount }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">检测数量</span>
              <span class="stat-value">{{ totalDetections }}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">FPS</span>
              <span class="stat-value">{{ fps }}</span>
            </div>
          </div>

          <div class="recent-detections" v-if="recentDetections.length > 0">
            <h4>最近检测</h4>
            <div class="detection-list">
              <div v-for="(item, index) in recentDetections" :key="index" class="detection-item">
                <span class="category" :style="{ color: getCategoryColor(item.category) }">{{ item.category }}</span>
                <span class="name">{{ item.class_name_zh || item.category }}</span>
                <span class="confidence">{{ (item.confidence * 100).toFixed(1) }}%</span>
              </div>
            </div>
          </div>

          <div class="modal-actions">
            <button class="btn" :class="isActive ? 'stop-btn' : 'start-btn'" @click="toggleDetection" :disabled="!streamActive">
              {{ isActive ? '⏹ 停止监测' : '▶ 开始监测' }}
            </button>
            <button v-if="cameraMode === 'local'" class="btn switch-btn" @click="switchCamera" :disabled="!streamActive">
              🔄 切换摄像头
            </button>
            <button v-if="cameraMode === 'rtsp'" class="btn switch-btn" @click="disconnectRtsp" :disabled="!streamActive">
              🔌 断开连接
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script>
import { ref, nextTick, onUnmounted } from 'vue'
import { detectBase64, detectRtsp, getRtspStreamUrl } from '../api'

const CATEGORY_COLORS = {
  '有害垃圾': '#ef4444',
  '厨余垃圾': '#22c55e',
  '可回收物': '#3b82f6',
  '其他垃圾': '#f97316'
}

export default {
  name: 'RealtimeCamera',
  emits: ['detection-result'],
  setup(props, { emit }) {
    const showModal = ref(false)
    const video = ref(null)
    const canvas = ref(null)
    const overlay = ref(null)
    const rtspInput = ref(null)
    const stream = ref(null)
    const streamActive = ref(false)
    const isActive = ref(false)
    const loading = ref(false)
    const facingMode = ref('user')
    const lastDetection = ref(null)
    const recentDetections = ref([])
    const frameCount = ref(0)
    const totalDetections = ref(0)
    const fps = ref(0)
    const cameraMode = ref('local')
    const rtspUrl = ref('')
    const mjpegSrc = ref('')

    let detectionTimer = null
    let lastFrameTime = 0
    let frameTimes = []
    let isDetecting = false

    function switchMode(mode) {
      if (mode === cameraMode.value) return
      stopDetection()
      if (cameraMode.value === 'local' && stream.value) {
        stream.value.getTracks().forEach(t => t.stop())
        stream.value = null
      }
      if (cameraMode.value === 'rtsp') {
        mjpegSrc.value = ''
      }
      streamActive.value = false
      cameraMode.value = mode
      lastDetection.value = null
      recentDetections.value = []

      if (mode === 'local') {
        nextTick(() => startStream())
      }
    }

    async function openRealtime() {
      showModal.value = true
      streamActive.value = false
      isActive.value = false
      loading.value = false
      lastDetection.value = null
      recentDetections.value = []
      await nextTick()
      if (cameraMode.value === 'local') {
        loading.value = true
        await startStream()
        loading.value = false
      }
    }

    async function startStream() {
      try {
        if (stream.value) {
          stream.value.getTracks().forEach(t => t.stop())
          stream.value = null
        }

        const constraints = {
          video: {
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: facingMode.value
          }
        }

        stream.value = await navigator.mediaDevices.getUserMedia(constraints)
        await nextTick()

        if (video.value) {
          video.value.srcObject = stream.value
          await new Promise((resolve) => {
            video.value.onloadedmetadata = () => {
              video.value.play()
              resolve()
            }
          })
          streamActive.value = true
          initOverlay()
        }
      } catch (e) {
        console.error('摄像头访问失败:', e)
        let msg = '无法访问摄像头'
        if (e.name === 'NotAllowedError') {
          msg = '摄像头权限被拒绝，请在浏览器设置中允许访问摄像头'
        } else if (e.name === 'NotFoundError') {
          msg = '未找到摄像头设备'
        } else if (e.name === 'NotReadableError') {
          msg = '摄像头被其他程序占用'
        }
        alert(msg)
        closeRealtime()
      }
    }

    async function connectRtsp() {
      const url = rtspUrl.value.trim()
      if (!url) return

      loading.value = true
      try {
        mjpegSrc.value = getRtspStreamUrl(url)
        streamActive.value = true
        await nextTick()
        initOverlay()
      } catch (e) {
        alert('连接RTSP流失败: ' + (e.message || '未知错误'))
      } finally {
        loading.value = false
      }
    }

    function disconnectRtsp() {
      stopDetection()
      mjpegSrc.value = ''
      streamActive.value = false
      lastDetection.value = null
    }

    function setPreset(template) {
      rtspUrl.value = template
      nextTick(() => {
        if (rtspInput.value) rtspInput.value.focus()
      })
    }

    function initOverlay() {
      if (!overlay.value) return
      overlay.value.width = 640
      overlay.value.height = 480
    }

    async function switchCamera() {
      facingMode.value = facingMode.value === 'user' ? 'environment' : 'user'
      const wasActive = isActive.value
      if (isActive.value) stopDetection()
      await startStream()
      if (wasActive) {
        await nextTick()
        startDetection()
      }
    }

    function toggleDetection() {
      if (isActive.value) {
        stopDetection()
      } else {
        startDetection()
      }
    }

    function startDetection() {
      if (!streamActive.value) return
      isActive.value = true
      lastFrameTime = performance.now()
      frameCount.value = 0
      totalDetections.value = 0
      recentDetections.value = []
      frameTimes = []
      isDetecting = false

      scheduleDetection()
    }

    function scheduleDetection() {
      detectionTimer = setTimeout(async () => {
        if (!isActive.value) return
        await captureAndDetect()
        if (isActive.value) scheduleDetection()
      }, 300)
    }

    function stopDetection() {
      isActive.value = false
      isDetecting = false
      if (detectionTimer) {
        clearTimeout(detectionTimer)
        detectionTimer = null
      }
      clearOverlay()
    }

    function clearOverlay() {
      if (!overlay.value) return
      const ctx = overlay.value.getContext('2d')
      ctx.clearRect(0, 0, overlay.value.width, overlay.value.height)
    }

    async function captureAndDetect() {
      if (!isActive.value || isDetecting) return
      isDetecting = true

      try {
        let result
        if (cameraMode.value === 'rtsp') {
          result = await detectRtsp(rtspUrl.value.trim())
        } else {
          if (!video.value || !canvas.value) { isDetecting = false; return }
          const v = video.value
          const c = canvas.value
          c.width = v.videoWidth || 640
          c.height = v.videoHeight || 480
          const ctx = c.getContext('2d')
          ctx.drawImage(v, 0, 0, c.width, c.height)
          const base64 = c.toDataURL('image/jpeg', 0.8)
          result = await detectBase64(base64)
        }

        frameCount.value++
        const now = performance.now()
        frameTimes.push(now - lastFrameTime)
        if (frameTimes.length > 30) frameTimes.shift()
        const avgFrameTime = frameTimes.reduce((a, b) => a + b, 0) / frameTimes.length
        fps.value = Math.round(1000 / avgFrameTime)
        lastFrameTime = now

        if (result.detections && result.detections.length > 0) {
          lastDetection.value = result.detections[0]
          totalDetections.value += result.detections.length

          result.detections.forEach(d => {
            recentDetections.value.unshift(d)
          })
          if (recentDetections.value.length > 8) {
            recentDetections.value = recentDetections.value.slice(0, 8)
          }

          drawDetectionBoxes(result.detections)
          emit('detection-result', result)
        } else {
          lastDetection.value = null
          clearOverlay()
        }
      } catch (e) {
        console.error('检测失败:', e)
      } finally {
        isDetecting = false
      }
    }

    function drawDetectionBoxes(detections) {
      if (!overlay.value) return
      const ctx = overlay.value.getContext('2d')
      ctx.clearRect(0, 0, overlay.value.width, overlay.value.height)

      const scaleX = overlay.value.width / 640
      const scaleY = overlay.value.height / 480

      detections.forEach(d => {
        if (!d.bbox) return
        const [x1, y1, x2, y2] = d.bbox
        const color = CATEGORY_COLORS[d.category] || '#34d399'

        ctx.strokeStyle = color
        ctx.lineWidth = 2
        ctx.strokeRect(x1 * scaleX, y1 * scaleY, (x2 - x1) * scaleX, (y2 - y1) * scaleY)

        ctx.fillStyle = color
        const label = `${d.category} ${(d.confidence * 100).toFixed(0)}%`
        ctx.font = 'bold 14px sans-serif'
        const textWidth = ctx.measureText(label).width
        ctx.fillRect(x1 * scaleX, y1 * scaleY - 22, textWidth + 10, 22)

        ctx.fillStyle = '#fff'
        ctx.fillText(label, x1 * scaleX + 5, y1 * scaleY - 5)
      })
    }

    function closeRealtime() {
      stopDetection()
      showModal.value = false
      streamActive.value = false
      lastDetection.value = null
      recentDetections.value = []
      mjpegSrc.value = ''
      if (stream.value) {
        stream.value.getTracks().forEach(t => t.stop())
        stream.value = null
      }
    }

    function getCategoryColor(category) {
      return CATEGORY_COLORS[category] || '#34d399'
    }

    onUnmounted(() => {
      closeRealtime()
    })

    return {
      showModal, video, canvas, overlay, rtspInput, streamActive, isActive, loading,
      lastDetection, recentDetections, frameCount, totalDetections, fps,
      cameraMode, rtspUrl, mjpegSrc,
      openRealtime, switchCamera, toggleDetection, closeRealtime, getCategoryColor,
      switchMode, connectRtsp, disconnectRtsp, setPreset
    }
  }
}
</script>

<style scoped>
.realtime-card {
  background: var(--bg-secondary); border: 2px dashed rgba(168, 85, 247, 0.25);
  border-radius: 16px; padding: 32px 24px; text-align: center; transition: all 0.3s;
}
.realtime-card:hover { border-color: #a855f7; background: rgba(168, 85, 247, 0.05); }
.icon { font-size: 40px; margin-bottom: 12px; }
h3 { font-size: 18px; color: var(--text-primary); margin-bottom: 8px; }
p { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

.btn {
  color: white; border: none; padding: 10px 28px; border-radius: 8px;
  font-size: 14px; font-weight: 500; cursor: pointer; transition: all 0.3s;
}
.realtime-btn { background: linear-gradient(135deg, #a855f7, #8b5cf6); }
.realtime-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(168, 85, 247, 0.3); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.realtime-modal {
  position: fixed; top: 0; left: 0; width: 100%; height: 100%;
  z-index: 10000; display: flex; align-items: center; justify-content: center;
}
.modal-overlay { position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: var(--overlay-bg-strong); }
.modal-content {
  position: relative; background: var(--bg-secondary); border-radius: 16px; padding: 24px;
  max-width: 900px; width: 95%; max-height: 90vh; overflow-y: auto;
  z-index: 1; box-shadow: var(--modal-shadow);
}
.modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.modal-header h3 { color: #a855f7; }
.status-indicator { color: var(--text-secondary); font-size: 14px; padding: 4px 12px; border-radius: 12px; background: var(--bg-tertiary); }
.status-indicator.active { color: #22c55e; background: rgba(34, 197, 94, 0.2); }
.close-btn { background: none; border: none; color: var(--text-secondary); font-size: 20px; cursor: pointer; padding: 4px 8px; border-radius: 4px; }
.close-btn:hover { background: var(--btn-ghost-hover-bg); color: var(--text-primary); }

.source-switch {
  display: flex; gap: 8px; margin-bottom: 16px;
}
.source-btn {
  flex: 1; padding: 10px 16px; border: 2px solid var(--border-default);
  border-radius: 8px; background: var(--bg-primary); color: var(--text-secondary);
  font-size: 14px; cursor: pointer; transition: all 0.2s;
}
.source-btn:hover { border-color: #a855f7; color: var(--text-primary); }
.source-btn.active {
  border-color: #a855f7; background: rgba(168, 85, 247, 0.15);
  color: #a855f7; font-weight: 600;
}

.rtsp-input { margin-bottom: 16px; }
.rtsp-row { display: flex; gap: 8px; }
.rtsp-field {
  flex: 1; padding: 10px 14px; border: 1px solid var(--border-default);
  border-radius: 8px; background: var(--bg-primary); color: var(--text-primary);
  font-size: 13px; font-family: monospace; outline: none; transition: border-color 0.2s;
}
.rtsp-field:focus { border-color: #a855f7; }
.rtsp-field::placeholder { color: var(--text-muted); }
.connect-btn {
  padding: 10px 20px; background: linear-gradient(135deg, #a855f7, #8b5cf6);
  border: none; border-radius: 8px; color: white; font-size: 14px;
  cursor: pointer; white-space: nowrap;
}
.connect-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.rtsp-presets {
  display: flex; align-items: center; gap: 6px; margin-top: 8px; flex-wrap: wrap;
}
.preset-label { font-size: 12px; color: var(--text-muted); }
.preset-btn {
  padding: 3px 10px; border: 1px solid var(--border-accent);
  border-radius: 12px; background: var(--bg-hover); color: var(--text-secondary);
  font-size: 11px; cursor: pointer; transition: all 0.2s;
}
.preset-btn:hover { border-color: #a855f7; color: #a855f7; }

.video-container { border-radius: 8px; overflow: hidden; margin-bottom: 16px; position: relative; background: var(--video-bg); max-height: 45vh; }
.video-container video { width: 100%; max-height: 45vh; display: block; }
.rtsp-image { width: 100%; max-height: 45vh; display: block; object-fit: contain; }
.detection-overlay { position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; }
.video-placeholder { position: absolute; top: 0; left: 0; width: 100%; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--text-muted); }
.spinner { width: 48px; height: 48px; border: 4px solid var(--border-default); border-top-color: #a855f7; border-radius: 50%; animation: spin 0.8s linear infinite; margin-bottom: 12px; }
@keyframes spin { to { transform: rotate(360deg); } }

.detection-info { position: absolute; top: 16px; left: 16px; display: flex; align-items: center; gap: 12px; }
.category-badge { padding: 6px 16px; border-radius: 20px; color: white; font-size: 14px; font-weight: 600; }
.detection-info .confidence { color: #fff; font-size: 14px; background: rgba(0, 0, 0, 0.6); padding: 4px 8px; border-radius: 4px; }

.stats-bar { display: flex; gap: 24px; justify-content: center; margin-bottom: 16px; padding: 12px; background: var(--bg-primary); border-radius: 8px; }
.stat-item { display: flex; flex-direction: column; align-items: center; }
.stat-label { font-size: 12px; color: var(--text-muted); margin-bottom: 4px; }
.stat-value { font-size: 18px; color: var(--text-primary); font-weight: 600; }

.recent-detections { margin-bottom: 16px; max-height: 120px; overflow-y: auto; }
.recent-detections h4 { color: var(--text-primary); margin-bottom: 8px; font-size: 14px; }
.detection-list { display: flex; flex-direction: column; gap: 4px; }
.detection-item { display: flex; align-items: center; gap: 10px; padding: 4px 8px; background: var(--bg-primary); border-radius: 4px; font-size: 12px; }
.detection-item .category { font-weight: 500; }
.detection-item .name { flex: 1; color: var(--text-primary); }
.detection-item .confidence { color: var(--text-secondary); }

.modal-actions { display: flex; gap: 12px; justify-content: center; }
.start-btn { background: linear-gradient(135deg, #a855f7, #8b5cf6); padding: 12px 32px; }
.start-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(168, 85, 247, 0.3); }
.stop-btn { background: linear-gradient(135deg, #ef4444, #dc2626); padding: 12px 32px; }
.stop-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(239, 68, 68, 0.3); }
.switch-btn { background: var(--bg-tertiary); padding: 12px 24px; }
.switch-btn:hover:not(:disabled) { background: var(--scrollbar-thumb); }
</style>
