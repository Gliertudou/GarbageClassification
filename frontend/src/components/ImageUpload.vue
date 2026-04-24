<template>
  <div class="upload-card" @dragover.prevent="dragover = true" @dragleave="dragover = false" @drop.prevent="onDrop"
       :class="{ dragover }">
    <div class="icon">📁</div>
    <h3>上传图片</h3>
    <p>拖拽图片到此处或点击选择</p>
    <input type="file" ref="fileInput" accept="image/*" @change="onFileChange" hidden />
    <button class="btn" @click="$refs.fileInput.click()" :disabled="loading">
      {{ loading ? '检测中...' : '选择图片' }}
    </button>
  </div>
</template>

<script>
import { ref } from 'vue'

export default {
  name: 'ImageUpload',
  props: { loading: Boolean },
  emits: ['image-selected'],
  setup(props, { emit }) {
    const fileInput = ref(null)
    const dragover = ref(false)

    function onFileChange(e) {
      const file = e.target.files[0]
      if (file) emit('image-selected', file)
    }

    function onDrop(e) {
      dragover.value = false
      const file = e.dataTransfer.files[0]
      if (file && file.type.startsWith('image/')) {
        emit('image-selected', file)
      }
    }

    return { fileInput, dragover, onFileChange, onDrop }
  }
}
</script>

<style scoped>
.upload-card {
  background: var(--bg-secondary);
  border: 2px dashed var(--border-accent-strong);
  border-radius: 16px;
  padding: 32px 24px;
  text-align: center;
  transition: all 0.3s;
  cursor: pointer;
}

.upload-card:hover,
.upload-card.dragover {
  border-color: #38bdf8;
  background: rgba(56, 189, 248, 0.05);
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
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: white;
  border: none;
  padding: 10px 28px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s;
}

.btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(56, 189, 248, 0.3);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
