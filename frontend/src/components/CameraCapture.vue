﻿﻿<template>
  <div class="camera-card">
    <div class="icon">📷</div>
    <h3>实时拍照</h3>
    <p>打开摄像头拍摄垃圾照片</p>
    <button class="btn camera-btn" @click="openCamera" :disabled="loading">
      {{ loading ? '检测中...' : '打开摄像头' }}
    </button>

    <Teleport to="body">
      <div class="camera-modal" v-if="showModal">
        <div class="modal-overlay" @click="closeCamera"></div>
        <div class="modal-content">
          <div class="modal-header">
            <h3>📷 摄像头</h3>
            <button class="close-btn" @click="closeCamera">✕</button>
          </div>
          <div class="video-container">
            <video ref="video" autoplay playsinline muted></video>
            <div class="video-placeholder" v-if="!streamActive">
              <div class="spinner-small"></div>
              <p>正在启动摄像头...</p>
            </div>
          </div>
          <div class="modal-actions">
            <button class="btn capture-btn" @click="capture" :disabled="!streamActive">📸 拍照</button>
            <button class="btn switch-btn" @click="switchCamera" :disabled="!streamActive">🔄 切换</button>
          </div>
        </div>
      </div>
    </Teleport>

    <canvas ref="canvas" style="display:none"></canvas>
  </div>
</template>

<script>
import { ref, nextTick, onUnmounted } from 'vue'

export default {
  name: 'CameraCapture',
  props: { loading: Boolean },
  emits: ['image-captured'],
  setup(props, { emit }) {
    const showModal = ref(false)
    const video = ref(null)
    const canvas = ref(null)
    const stream = ref(null)
    const streamActive = ref(false)
    const facingMode = ref('user')

    async function openCamera() {
      showModal.value = true
      streamActive.value = false
      await nextTick()
      await startStream()
    }

    async function startStream() {
      try {
        if (stream.value) {
          stream.value.getTracks().forEach(t => t.stop())
          stream.value = null
        }
        streamActive.value = false

        const constraints = {
          video: {
            width: { ideal: 1280 },
            height: { ideal: 720 }
          }
        }

        const devices = await navigator.mediaDevices.enumerateDevices()
        const videoDevices = devices.filter(d => d.kind === 'videoinput')

        if (videoDevices.length > 1 && facingMode.value) {
          constraints.video.facingMode = facingMode.value
        } else if (videoDevices.length === 1) {
          constraints.video.deviceId = { exact: videoDevices[0].deviceId }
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
        } else if (e.name === 'OverconstrainedError') {
          msg = '摄像头不支持请求的配置'
        } else {
          msg = '摄像头访问失败: ' + e.message
        }
        alert(msg)
        closeCamera()
      }
    }

    async function switchCamera() {
      facingMode.value = facingMode.value === 'environment' ? 'user' : 'environment'
      await startStream()
    }

    function capture() {
      if (!video.value || !canvas.value || !streamActive.value) return
      const v = video.value
      const c = canvas.value
      c.width = v.videoWidth || 640
      c.height = v.videoHeight || 480
      const ctx = c.getContext('2d')
      ctx.drawImage(v, 0, 0, c.width, c.height)
      const base64 = c.toDataURL('image/jpeg', 0.9)
      emit('image-captured', base64)
      closeCamera()
    }

    function closeCamera() {
      showModal.value = false
      streamActive.value = false
      if (stream.value) {
        stream.value.getTracks().forEach(t => t.stop())
        stream.value = null
      }
    }

    onUnmounted(() => {
      closeCamera()
    })

    return { showModal, video, canvas, streamActive, openCamera, switchCamera, capture, closeCamera }
  }
}
</script>

<style scoped>
.camera-card {
  background: var(--bg-secondary);
  border: 2px dashed rgba(52, 211, 153, 0.25);
  border-radius: 16px;
  padding: 32px 24px;
  text-align: center;
  transition: all 0.3s;
}

.camera-card:hover {
  border-color: #34d399;
  background: rgba(52, 211, 153, 0.05);
}

.icon {
  font-size: 40px;
  margin-bottom: 12px;
}

h3 {
  font-size: 18px;
  color: var(--text-primary);
  margin-bottom: 8px;
}

p {
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 16px;
}

.btn {
  color: white;
  border: none;
  padding: 10px 28px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s;
}

.camera-btn {
  background: linear-gradient(135deg, #34d399, #38bdf8);
}

.camera-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(52, 211, 153, 0.3);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.camera-modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: var(--overlay-bg-strong);
}

.modal-content {
  position: relative;
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 24px;
  max-width: 640px;
  width: 90%;
  z-index: 1;
  box-shadow: var(--modal-shadow);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.modal-header h3 {
  color: #38bdf8;
}

.close-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 20px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.close-btn:hover {
  background: var(--btn-ghost-hover-bg);
  color: var(--text-primary);
}

.video-container {
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 16px;
  position: relative;
  background: var(--video-bg);
  min-height: 240px;
}

.video-container video {
  width: 100%;
  display: block;
  border-radius: 8px;
}

.video-placeholder {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}

.spinner-small {
  width: 32px;
  height: 32px;
  border: 3px solid var(--border-default);
  border-top-color: #38bdf8;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 12px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.capture-btn {
  background: linear-gradient(135deg, #f472b6, #fb923c);
  padding: 12px 32px;
}

.capture-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(244, 114, 182, 0.3);
}

.switch-btn {
  background: var(--bg-tertiary);
  padding: 12px 24px;
}

.switch-btn:hover:not(:disabled) {
  background: var(--scrollbar-thumb);
}
</style>
