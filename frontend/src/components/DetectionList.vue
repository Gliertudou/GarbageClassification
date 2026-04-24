<template>
  <div class="detection-list">
    <h3>📋 检测详情</h3>
    <div class="list-container" v-if="detections.length">
      <div v-for="(det, idx) in detections" :key="idx" class="det-item">
        <div class="det-color" :style="{ background: det.category_info?.color || '#666' }"></div>
        <div class="det-body">
          <div class="det-name">
            <span class="zh-name">{{ det.class_name_zh }}</span>
            <span class="en-name" v-if="det.class_name !== det.class_name_zh">{{ det.class_name }}</span>
          </div>
          <div class="det-meta">
            <span class="det-category" :style="{ color: det.category_info?.color }">
              {{ det.category_info?.name || det.category }}
            </span>
            <span class="det-conf">
              置信度: {{ (det.confidence * 100).toFixed(1) }}%
            </span>
            <div class="conf-bar">
              <div class="conf-fill" :style="{ width: (det.confidence * 100) + '%', background: det.category_info?.color }"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="empty" v-else>
      <p>未检测到任何垃圾物品</p>
    </div>
  </div>
</template>

<script>
export default {
  name: 'DetectionList',
  props: {
    detections: { type: Array, default: () => [] }
  }
}
</script>

<style scoped>
.detection-list {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 20px;
  border: 1px solid var(--card-border);
}

h3 {
  color: #38bdf8;
  margin-bottom: 16px;
  font-size: 16px;
}

.list-container {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 400px;
  overflow-y: auto;
}

.det-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  background: var(--bg-hover);
  border-radius: 8px;
}

.det-color {
  width: 4px;
  min-height: 40px;
  border-radius: 2px;
  flex-shrink: 0;
}

.det-body {
  flex: 1;
}

.det-name {
  margin-bottom: 6px;
}

.zh-name {
  font-weight: 700;
  font-size: 15px;
  color: var(--text-primary);
  margin-right: 8px;
}

.en-name {
  font-size: 12px;
  color: var(--text-muted);
}

.det-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
}

.det-category {
  font-weight: 500;
}

.det-conf {
  color: var(--text-secondary);
}

.conf-bar {
  flex: 1;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.conf-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.5s ease;
}

.empty {
  text-align: center;
  padding: 32px;
  color: var(--text-muted);
}
</style>
