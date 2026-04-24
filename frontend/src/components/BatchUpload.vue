﻿﻿<template>
  <div class="batch-card" @dragover.prevent="dragover = true" @dragleave="dragover = false" @drop.prevent="onDrop"
       :class="{ dragover }">
    <div class="icon">📂</div>
    <h3>批量检测</h3>
    <p>选择多张图片批量识别</p>
    <input ref="fileInput" type="file" accept="image/*" multiple style="display:none" @change="handleFileSelect">
    <div class="btn-group">
      <button class="btn select-btn" @click="fileInput.click()" :disabled="processing">
        📁 选择图片
      </button>
      <button class="btn start-btn" @click="startBatch" :disabled="fileList.length === 0 || processing">
        {{ processing ? '检测中...' : '🚀 开始检测' }}
      </button>
    </div>

    <div class="file-list" v-if="fileList.length > 0">
      <div class="file-list-header">
        <span>已选 {{ fileList.length }} 张图片</span>
        <button class="clear-all-btn" @click="clearAll" :disabled="processing">全部清除</button>
      </div>
      <div class="file-grid">
        <div v-for="(item, idx) in fileList" :key="idx" class="file-thumb">
          <img :src="item.preview" alt="" />
          <div class="file-name" :title="item.file.name">{{ item.file.name }}</div>
          <button class="remove-btn" @click.stop="removeFile(idx)" :disabled="processing" title="移除">✕</button>
          <div class="thumb-status" v-if="item.status">
            <span v-if="item.status === 'done'" class="status-ok">✓</span>
            <span v-else-if="item.status === 'error'" class="status-err">✗</span>
          </div>
        </div>
      </div>
    </div>

    <div class="progress-bar" v-if="processing">
      <div class="progress-fill" :style="{ width: progressPercent + '%' }"></div>
      <span class="progress-text">{{ completedCount }} / {{ fileList.length }}</span>
    </div>
  </div>
</template>

<script>
import { ref, computed, onUnmounted } from 'vue'
import { detectBatch } from '../api'

export default {
  name: 'BatchUpload',
  emits: ['batch-result', 'processing-change'],
  setup(props, { emit }) {
    const fileInput = ref(null)
    const dragover = ref(false)
    const fileList = ref([])
    const processing = ref(false)
    const completedCount = ref(0)

    const progressPercent = computed(() => {
      if (fileList.value.length === 0) return 0
      return Math.round((completedCount.value / fileList.value.length) * 100)
    })

    function handleFileSelect(event) {
      const files = Array.from(event.target.files)
      addFiles(files)
      if (fileInput.value) fileInput.value.value = ''
    }

    function onDrop(event) {
      dragover.value = false
      const files = Array.from(event.dataTransfer.files).filter(f => f.type.startsWith('image/'))
      addFiles(files)
    }

    function addFiles(files) {
      for (const file of files) {
        if (!file.type.startsWith('image/')) continue
        const preview = URL.createObjectURL(file)
        fileList.value.push({ file, preview, status: null })
      }
    }

    function removeFile(idx) {
      const item = fileList.value[idx]
      if (item.preview) URL.revokeObjectURL(item.preview)
      fileList.value.splice(idx, 1)
    }

    function clearAll() {
      for (const item of fileList.value) {
        if (item.preview) URL.revokeObjectURL(item.preview)
      }
      fileList.value = []
    }

    async function startBatch() {
      if (fileList.value.length === 0) return
      processing.value = true
      completedCount.value = 0
      emit('processing-change', true)

      for (const item of fileList.value) {
        item.status = null
      }

      try {
        const files = fileList.value.map(item => item.file)
        const result = await detectBatch(files)

        completedCount.value = fileList.value.length
        for (let i = 0; i < fileList.value.length; i++) {
          const r = result.results?.find(r => r.index === i)
          if (r) {
            fileList.value[i].status = r.error ? 'error' : 'done'
          } else {
            fileList.value[i].status = 'done'
          }
        }

        emit('batch-result', result)
      } catch (e) {
        const errMsg = e.response?.data?.error || e.message || '批量检测失败'
        emit('batch-result', { error: errMsg })
      } finally {
        processing.value = false
        emit('processing-change', false)
      }
    }

    onUnmounted(() => {
      clearAll()
    })

    return {
      fileInput, dragover, fileList, processing, completedCount, progressPercent,
      handleFileSelect, onDrop, removeFile, clearAll, startBatch
    }
  }
}
</script>

<style scoped>
.batch-card {
  background: var(--bg-secondary);
  border: 2px dashed rgba(167, 139, 250, 0.25);
  border-radius: 16px;
  padding: 32px 24px;
  text-align: center;
  transition: all 0.3s;
  grid-column: 1 / -1;
}

.batch-card:hover,
.batch-card.dragover {
  border-color: #a78bfa;
  background: rgba(167, 139, 250, 0.05);
}

.icon { font-size: 40px; margin-bottom: 12px; }
h3 { font-size: 18px; color: var(--text-primary); margin-bottom: 8px; }
p { font-size: 13px; color: var(--text-muted); margin-bottom: 16px; }

.btn-group {
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-bottom: 16px;
}

.btn {
  color: white; border: none; padding: 10px 24px; border-radius: 8px;
  font-size: 14px; font-weight: 500; cursor: pointer; transition: all 0.3s;
}
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.select-btn {
  background: rgba(167, 139, 250, 0.2);
  border: 1px solid rgba(167, 139, 250, 0.3);
  color: #a78bfa;
}
.select-btn:hover:not(:disabled) { background: rgba(167, 139, 250, 0.3); }

.start-btn {
  background: linear-gradient(135deg, #a78bfa, #8b5cf6);
}
.start-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(167, 139, 250, 0.3);
}

.file-list {
  text-align: left;
  margin-top: 16px;
}

.file-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--text-secondary);
}

.clear-all-btn {
  background: none;
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  padding: 2px 10px;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
}
.clear-all-btn:hover:not(:disabled) { color: #f87171; border-color: #f87171; }

.file-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  gap: 10px;
  max-height: 240px;
  overflow-y: auto;
}

.file-thumb {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  background: var(--bg-primary);
  border: 1px solid var(--border-default);
  transition: border-color 0.2s;
}

.file-thumb:hover { border-color: #a78bfa; }

.file-thumb img {
  width: 100%;
  height: 70px;
  object-fit: cover;
  display: block;
}

.file-name {
  font-size: 10px;
  color: var(--text-secondary);
  padding: 4px 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.remove-btn {
  position: absolute;
  top: 2px;
  right: 2px;
  background: var(--overlay-bg);
  border: none;
  color: #f87171;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  font-size: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.2s;
}

.file-thumb:hover .remove-btn { opacity: 1; }
.remove-btn:disabled { opacity: 0.3; }

.thumb-status {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
}

.status-ok { color: #34d399; }
.status-err { color: #f87171; }

.progress-bar {
  position: relative;
  height: 24px;
  background: var(--bg-primary);
  border-radius: 12px;
  overflow: hidden;
  margin-top: 16px;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(135deg, #a78bfa, #8b5cf6);
  border-radius: 12px;
  transition: width 0.3s ease;
}

.progress-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 12px;
  font-weight: 600;
  color: var(--text-primary);
}
</style>
