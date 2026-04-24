<template>
  <div class="video-card">
    <div class="icon">🎬</div>
    <h3>视频检测</h3>
    <p>上传视频文件进行批量检测</p>
    <button class="btn video-btn" @click="selectVideo" :disabled="uploading">
      {{ uploading ? '处理中...' : '选择视频' }}
    </button>
    <input ref="fileInput" type="file" accept="video/mp4,video/avi,video/quicktime,video/x-msvideo,video/webm,video/x-matroska" style="display:none" @change="handleFileChange">
  </div>
</template>

<script>
import { ref } from 'vue'
import { detectVideoFile } from '../api'

export default {
  name: 'VideoUpload',
  emits: ['detection-result', 'uploading-change'],
  setup(props, { emit }) {
    const fileInput = ref(null)
    const uploading = ref(false)

    function selectVideo() {
      fileInput.value.click()
    }

    async function handleFileChange(event) {
      const file = event.target.files[0]
      if (!file) return

      const maxSize = 500 * 1024 * 1024
      if (file.size > maxSize) {
        alert('视频文件过大，请选择500MB以内的文件')
        if (fileInput.value) fileInput.value.value = ''
        return
      }

      uploading.value = true
      emit('uploading-change', true)

      try {
        const result = await detectVideoFile(file, 30)
        emit('detection-result', result)
      } catch (e) {
        const errMsg = e.response?.data?.error || e.message || '视频检测失败'
        emit('detection-result', { error: errMsg })
      } finally {
        uploading.value = false
        emit('uploading-change', false)
        if (fileInput.value) fileInput.value.value = ''
      }
    }

    return {
      fileInput, uploading, selectVideo, handleFileChange
    }
  }
}
</script>

<style scoped>
.video-card {
  background: var(--bg-secondary);
  border: 2px dashed rgba(251, 146, 60, 0.25);
  border-radius: 16px;
  padding: 32px 24px;
  text-align: center;
  transition: all 0.3s;
}

.video-card:hover {
  border-color: #fb923c;
  background: rgba(251, 146, 60, 0.05);
}

.icon { font-size: 40px; margin-bottom: 12px; }
h3 { font-size: 18px; color: var(--text-primary); margin-bottom: 8px; }
p { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

.btn {
  color: white; border: none; padding: 10px 28px; border-radius: 8px;
  font-size: 14px; font-weight: 500; cursor: pointer; transition: all 0.3s;
}
.video-btn { background: linear-gradient(135deg, #fb923c, #f97316); }
.video-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 4px 16px rgba(251, 146, 60, 0.3); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
