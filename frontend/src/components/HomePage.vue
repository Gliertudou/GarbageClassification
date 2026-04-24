﻿﻿<template>
  <!-- 工作区主容器 -->
  <div class="workspace">
    <!-- 上传区域 -->
    <div class="upload-section">
      <ImageUpload @image-selected="onImageSelected" :loading="loading" />
      <CameraCapture @image-captured="onImageCaptured" :loading="loading" />
      <VideoUpload @detection-result="onVideoDetectionResult" @uploading-change="onVideoUploading" />
      <RealtimeCamera @detection-result="onRealtimeDetectionResult" />
      <BatchUpload @batch-result="onBatchResult" @processing-change="onBatchProcessing" />
    </div>
    <div class="result-section"> 
    </div>
    <!-- 图片预览区域 -->
    <transition name="fade" mode="out-in">
      <div class="preview-section" v-if="previewUrl && !videoResult && !batchResult" key="preview">
        <div class="preview-card">
          <div class="preview-header">
            <h3>📸 图片预览</h3>
            <button class="clear-btn" @click="clearPreview" title="清除">✕</button>
          </div>
          <div class="preview-container" ref="previewContainer">
            <img :src="previewUrl" alt="预览" ref="previewImg" @load="onImageLoad" />
            <div class="overlay-boxes" v-if="imageLoaded">
              <div
                v-for="(det, idx) in bboxDetections"
                :key="idx"
                class="detect-box"
                :style="getBoxStyle(det)"
              >
                <span class="box-label" :style="{ background: det.category_info?.color || '#333' }">
                  {{ det.class_name_zh }} {{ (det.confidence * 100).toFixed(1) }}%
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </transition>

    <!-- 检测结果区域 -->
    <transition name="fade" mode="out-in">
      <div class="result-section" v-if="result && !videoResult && !batchResult" key="result">
        <CategoryResult :summary="result.category_summary" :total="result.total_count" :fullResult="result" />
        <DetectionList :detections="result.detections" />
      </div>
    </transition>

    <!-- 视频检测结果 -->
    <transition name="fade" mode="out-in">
      <VideoResult v-if="videoResult && !videoResult.error" :result="videoResult" @close="clearVideoResult" key="video" />
    </transition>

    <!-- 视频错误提示 -->
    <div class="video-error" v-if="videoResult && videoResult.error">
      <div class="error-icon">⚠️</div>
      <p>{{ videoResult.error }}</p>
      <button class="retry-btn" @click="clearVideoResult">🎬 重新选择视频</button>
    </div>

    <!-- 批量检测结果 -->
    <transition name="fade" mode="out-in">
      <BatchResult v-if="batchResult && !batchResult.error" :result="batchResult" @close="clearBatchResult" key="batch" />
    </transition>

    <!-- 批量检测错误提示 -->
    <div class="batch-error" v-if="batchResult && batchResult.error">
      <div class="error-icon">⚠️</div>
      <p>{{ batchResult.error }}</p>
      <button class="retry-btn" @click="clearBatchResult">📂 重新批量检测</button>
    </div>

    <!-- 空状态 -->
    <div class="empty-state" v-if="!previewUrl && !loading && !result && !videoResult && !videoUploading && !batchResult && !batchProcessing">
      <div class="empty-icon">🔍</div>
      <p>上传图片、拍照、视频检测或开启实时监测</p>
      <p class="empty-hint">支持 JPG、PNG、BMP 等常见图片格式和 MP4、AVI 等视频格式</p>
    </div>

    <!-- 加载状态 -->
    <div class="loading-state" v-if="loading && !videoUploading && !batchProcessing">
      <div class="spinner"></div>
      <p>正在检测中...</p>
    </div>

    <!-- 视频处理状态 -->
    <div class="loading-state video-loading" v-if="videoUploading">
      <div class="spinner video-spinner"></div>
      <p>正在处理视频，请耐心等待...</p>
      <p class="loading-hint">视频检测需要逐帧分析，可能需要较长时间</p>
    </div>

    <!-- 批量处理状态 -->
    <div class="loading-state batch-loading" v-if="batchProcessing">
      <div class="spinner batch-spinner"></div>
      <p>正在批量检测图片，请耐心等待...</p>
      <p class="loading-hint">处理时间与图片数量和大小相关</p>
    </div>

    <!-- 错误状态 -->
    <transition name="fade">
      <div class="error-state" v-if="error">
        <div class="error-icon">⚠️</div>
        <p>{{ error }}</p>
        <button class="retry-btn" @click="retryLastAction">🔄 重试</button>
      </div>
    </transition>

    <!-- 分类指南 -->
    <CategoryGuide />
  </div>
</template>

<script>
// 导入Vue组合式API
import { ref, computed, nextTick, onUnmounted } from 'vue'
// 导入组件
import ImageUpload from './ImageUpload.vue'
import CameraCapture from './CameraCapture.vue'
import VideoUpload from './VideoUpload.vue'
import RealtimeCamera from './RealtimeCamera.vue'
import CategoryResult from './CategoryResult.vue'
import DetectionList from './DetectionList.vue'
import CategoryGuide from './CategoryGuide.vue'
import VideoResult from './VideoResult.vue'
import BatchUpload from './BatchUpload.vue'
import BatchResult from './BatchResult.vue'
// 导入API
import { detectImage, detectBase64 } from '../api'

export default {
  name: 'HomePage',
  components: { ImageUpload, CameraCapture, VideoUpload, RealtimeCamera, CategoryResult, DetectionList, CategoryGuide, VideoResult, BatchUpload, BatchResult },
  setup() {
    // 状态变量
    const previewUrl = ref(null)       // 预览图片URL
    const result = ref(null)           // 检测结果
    const loading = ref(false)         // 加载状态
    const error = ref(null)            // 错误信息
    const previewImg = ref(null)       // 预览图片元素
    const previewContainer = ref(null) // 预览容器
    const imageLoaded = ref(false)     // 图片加载完成状态
    const videoResult = ref(null)      // 视频检测结果
    const videoUploading = ref(false)  // 视频上传状态
    const batchResult = ref(null)      // 批量检测结果
    const batchProcessing = ref(false) // 批量处理状态
    let lastAction = null             // 最后一次操作

    // 计算属性：获取带边界框的检测结果
    const bboxDetections = computed(() => {
      return result.value?.detections?.filter(d => d.bbox) || []
    })

    // 释放预览URL
    function revokePreviewUrl() {
      if (previewUrl.value && previewUrl.value.startsWith('blob:')) {
        URL.revokeObjectURL(previewUrl.value)
      }
    }

    // 获取错误信息
    function getErrorMessage(e) {
      return e.response?.data?.error || '检测失败，请检查后端服务是否启动'
    }

    // 图片加载完成
    async function onImageLoad() {
      imageLoaded.value = true
      await nextTick()
    }

    // 图片选择处理
    async function onImageSelected(file) {
      error.value = null
      result.value = null
      imageLoaded.value = false
      videoResult.value = null
      batchResult.value = null
      revokePreviewUrl()
      const thumbSrc = URL.createObjectURL(file)
      previewUrl.value = thumbSrc
      loading.value = true
      lastAction = { type: 'file', data: file }

      try {
        result.value = await detectImage(file)
        await nextTick()
      } catch (e) {
        error.value = getErrorMessage(e)
      } finally {
        loading.value = false
      }
    }

    // 拍照处理
    async function onImageCaptured(base64Data) {
      error.value = null
      result.value = null
      imageLoaded.value = false
      videoResult.value = null
      batchResult.value = null
      revokePreviewUrl()
      previewUrl.value = base64Data
      loading.value = true
      lastAction = { type: 'base64', data: base64Data }

      try {
        result.value = await detectBase64(base64Data)
        await nextTick()
      } catch (e) {
        error.value = getErrorMessage(e)
      } finally {
        loading.value = false
      }
    }

    // 视频检测结果处理
    function onVideoDetectionResult(vResult) {
      videoResult.value = vResult
    }

    // 视频上传状态处理
    function onVideoUploading(isUploading) {
      videoUploading.value = isUploading
      if (isUploading) {
        result.value = null
        revokePreviewUrl()
        previewUrl.value = null
        error.value = null
        videoResult.value = null
        batchResult.value = null
      }
    }

    // 清除视频结果
    function clearVideoResult() {
      videoResult.value = null
    }

    // 批量检测结果处理
    function onBatchResult(bResult) {
      batchResult.value = bResult
    }

    // 批量处理状态
    function onBatchProcessing(isProcessing) {
      batchProcessing.value = isProcessing
      if (isProcessing) {
        result.value = null
        revokePreviewUrl()
        previewUrl.value = null
        error.value = null
        videoResult.value = null
        batchResult.value = null
      }
    }

    // 清除批量结果
    function clearBatchResult() {
      batchResult.value = null
    }

    // 重试最后一次操作
    async function retryLastAction() {
      if (!lastAction) return
      error.value = null
      loading.value = true
      try {
        if (lastAction.type === 'file') {
          result.value = await detectImage(lastAction.data)
        } else {
          result.value = await detectBase64(lastAction.data)
        }
      } catch (e) {
        error.value = getErrorMessage(e)
      } finally {
        loading.value = false
      }
    }

    // 实时检测结果处理
    function onRealtimeDetectionResult(detectionResult) {
      if (detectionResult.total_count > 0) {
        result.value = detectionResult
      }
    }

    // 清除预览
    function clearPreview() {
      revokePreviewUrl()
      previewUrl.value = null
      result.value = null
      error.value = null
      imageLoaded.value = false
    }

    // 获取边界框样式
    function getBoxStyle(det) {
      if (!det.bbox || !previewImg.value || !imageLoaded.value) return {}
      const img = previewImg.value
      const displayW = img.clientWidth
      const displayH = img.clientHeight
      if (!displayW || !displayH) return {}

      const naturalW = img.naturalWidth
      const naturalH = img.naturalHeight
      if (!naturalW || !naturalH) return {}

      const scaleX = displayW / naturalW
      const scaleY = displayH / naturalH

      const [x1, y1, x2, y2] = det.bbox
      return {
        left: (x1 * scaleX) + 'px',
        top: (y1 * scaleY) + 'px',
        width: ((x2 - x1) * scaleX) + 'px',
        height: ((y2 - y1) * scaleY) + 'px',
        borderColor: det.category_info?.color || '#00ff00'
      }
    }

    // 组件卸载时释放资源
    onUnmounted(() => {
      revokePreviewUrl()
    })

    return {
      previewUrl, result, loading, error, previewImg, previewContainer,
      imageLoaded, videoResult, videoUploading, batchResult, batchProcessing, bboxDetections,
      onImageLoad, onImageSelected, onImageCaptured,
      onVideoDetectionResult, onVideoUploading, onRealtimeDetectionResult,
      onBatchResult, onBatchProcessing,
      retryLastAction, clearPreview, clearVideoResult, clearBatchResult, getBoxStyle
    }
  }
}
</script>

<style scoped>
/* 工作区样式 */
.workspace {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 上传区域 */
.upload-section {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

/* 预览区域 */
.preview-section {
  width: 100%;
}

.preview-card {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 20px;
  border: 1px solid var(--card-border);
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.preview-header h3 {
  font-size: 16px;
  color: #38bdf8;
  margin: 0;
}

.clear-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 16px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.clear-btn:hover {
  background: var(--btn-ghost-hover-bg);
  color: var(--text-primary);
}

.preview-container {
  position: relative;
  display: inline-block;
  max-width: 100%;
  overflow: visible;
}

.preview-container img {
  max-width: 100%;
  max-height: 500px;
  border-radius: 8px;
  display: block;
}

.overlay-boxes {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.detect-box {
  position: absolute;
  border: 2px solid #00ff00;
  border-radius: 4px;
  animation: boxAppear 0.3s ease;
}

@keyframes boxAppear {
  from { opacity: 0; transform: scale(0.9); }
  to { opacity: 1; transform: scale(1); }
}

.box-label {
  position: absolute;
  top: -24px;
  left: -2px;
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 3px 3px 3px 0;
  color: white;
  font-weight: 500;
  white-space: nowrap;
  z-index: 1;
}

/* 结果区域 */
.result-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

/* 空状态、加载状态、错误状态 */
.empty-state, .loading-state, .error-state, .video-error, .batch-error {
  text-align: center;
  padding: 60px 20px;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.empty-hint {
  font-size: 13px;
  margin-top: 8px;
  color: var(--text-dim);
}

.error-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.error-state, .video-error, .batch-error {
  color: #f87171;
}

.retry-btn {
  margin-top: 12px;
  background: rgba(248, 113, 113, 0.2);
  border: 1px solid rgba(248, 113, 113, 0.3);
  color: #f87171;
  padding: 8px 20px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.retry-btn:hover {
  background: rgba(248, 113, 113, 0.3);
}

/* 加载动画 */
.spinner {
  width: 48px;
  height: 48px;
  border: 4px solid var(--bg-secondary);
  border-top-color: #38bdf8;
  border-radius: 50%;
  margin: 0 auto 16px;
  animation: spin 0.8s linear infinite;
}

.video-spinner {
  border-top-color: #fb923c;
  width: 56px;
  height: 56px;
}

.batch-spinner {
  border-top-color: #a78bfa;
  width: 56px;
  height: 56px;
}

.video-loading .loading-hint,
.batch-loading .loading-hint {
  font-size: 13px;
  color: var(--text-dim);
  margin-top: 8px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* 过渡动画 */
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from, .fade-leave-to {
  opacity: 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .upload-section {
    grid-template-columns: 1fr;
  }
  .result-section {
    grid-template-columns: 1fr;
  }
}
</style>
