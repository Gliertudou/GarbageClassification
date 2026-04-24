﻿﻿<template>
  <div class="video-result" ref="resultRef">
    <div class="result-header">
      <h3>🎬 视频检测结果</h3>
      <div class="header-actions">
        <div class="export-group">
          <button class="export-btn xlsx-btn" @click="onExportExcel" title="导出Excel">📊 Excel</button>
          <button class="export-btn pdf-btn" @click="onExportPDF" title="导出PDF">📄 PDF</button>
        </div>
        <button class="close-btn" @click="$emit('close')" title="关闭">✕</button>
      </div>
    </div>

    <div class="stats-bar">
      <div class="stat-item">
        <span class="stat-label">视频时长</span>
        <span class="stat-value">{{ result.duration_str || formatDuration(result.duration) }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">总帧数</span>
        <span class="stat-value">{{ result.total_frames }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">检测帧数</span>
        <span class="stat-value">{{ result.sampled_frames }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">检测物品</span>
        <span class="stat-value highlight">{{ result.total_count }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">采样间隔</span>
        <span class="stat-value">每{{ result.sample_interval }}帧</span>
      </div>
    </div>

    <div class="chart-section" v-if="categoryList.length > 0">
      <h4>📊 分类统计</h4>
      <div class="chart-container">
        <div class="bar-chart">
          <div v-for="cat in categoryList" :key="cat.key" class="bar-row">
            <div class="bar-label">
              <span class="cat-icon">{{ cat.icon }}</span>
              <span class="cat-name">{{ cat.name }}</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: cat.percentage + '%', background: cat.color }"></div>
            </div>
            <div class="bar-value">
              <span class="count">{{ cat.count }}</span>
              <span class="percent">({{ cat.percentage }}%)</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="category-cards" v-if="categoryList.length > 0">
      <div v-for="cat in categoryList" :key="cat.key" class="cat-card" :style="{ borderLeftColor: cat.color }">
        <div class="cat-header">
          <span class="cat-icon-lg">{{ cat.icon }}</span>
          <span class="cat-name-lg" :style="{ color: cat.color }">{{ cat.name }}</span>
          <span class="cat-count">{{ cat.count }}次</span>
        </div>
        <div class="cat-items">
          <span v-for="(item, idx) in getTopItems(cat.key, 5)" :key="idx" class="item-chip">
            {{ item.name_zh }}
            <small>{{ (item.confidence * 100).toFixed(0) }}%</small>
          </span>
        </div>
      </div>
    </div>

    <div class="timeline-section" v-if="result.timeline && result.timeline.length > 0">
      <div class="timeline-header">
        <h4>📋 检测时间线</h4>
        <span class="timeline-count">共{{ result.timeline.length }}个关键帧</span>
      </div>
      <div class="timeline-list">
        <div v-for="(frame, idx) in displayTimeline" :key="idx" class="timeline-item">
          <div class="time-col">
            <span class="time-badge">{{ frame.time_str }}</span>
            <span class="frame-no">帧 #{{ frame.frame }}</span>
          </div>
          <div class="detect-col">
            <span v-for="(d, di) in frame.detections" :key="di" class="detect-tag"
              :style="{ borderColor: d.category_info?.color || '#666' }">
              <span class="detect-cat" :style="{ color: d.category_info?.color }">
                {{ d.category_info?.icon }} {{ d.category_info?.name }}
              </span>
              <span class="detect-name">{{ d.class_name_zh }}</span>
              <span class="detect-conf">{{ (d.confidence * 100).toFixed(1) }}%</span>
            </span>
          </div>
        </div>
      </div>
      <button v-if="result.timeline.length > showCount" class="load-more-btn" @click="showCount += 20">
        加载更多 ({{ Math.min(showCount, result.timeline.length) }}/{{ result.timeline.length }})
      </button>
    </div>

    <div class="empty-result" v-if="result.total_count === 0 && !result.error">
      <div class="empty-icon">🔍</div>
      <p>视频中未检测到垃圾物品</p>
      <p class="empty-hint">请尝试上传包含清晰垃圾物品的视频</p>
    </div>

    <div class="actions">
      <button class="btn new-btn" @click="$emit('close')">🎬 分析新视频</button>
    </div>
  </div>
</template>

<script>
import { ref, computed } from 'vue'
import { exportVideoExcel, exportVideoPDF } from '../exportUtils'

export default {
  name: 'VideoResult',
  props: {
    result: { type: Object, required: true }
  },
  emits: ['close'],
  setup(props) {
    const resultRef = ref(null)
    const showCount = ref(20)

    const categoryList = computed(() => {
      const summary = props.result.category_summary || {}
      const totalCount = props.result.total_count || 1
      return Object.entries(summary).map(([key, cat]) => ({
        key,
        name: cat.name,
        icon: cat.icon,
        color: cat.color,
        count: cat.count,
        percentage: ((cat.count / totalCount) * 100).toFixed(1)
      })).sort((a, b) => b.count - a.count)
    })

    const displayTimeline = computed(() => {
      const timeline = props.result.timeline || []
      return timeline.slice(0, showCount.value)
    })

    function getTopItems(catKey, limit) {
      const cat = props.result.category_summary?.[catKey]
      if (!cat || !cat.items) return []
      const uniqueMap = new Map()
      for (const item of cat.items) {
        const k = item.name_zh
        if (!uniqueMap.has(k) || uniqueMap.get(k).confidence < item.confidence) {
          uniqueMap.set(k, item)
        }
      }
      return Array.from(uniqueMap.values())
        .sort((a, b) => b.confidence - a.confidence)
        .slice(0, limit)
    }

    function formatDuration(seconds) {
      if (!seconds) return '00:00'
      const m = Math.floor(seconds / 60)
      const s = Math.floor(seconds % 60)
      return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
    }

    function onExportExcel() {
      exportVideoExcel(props.result)
    }

    async function onExportPDF() {
      await exportVideoPDF(props.result, resultRef.value)
    }

    return { resultRef, showCount, categoryList, displayTimeline, getTopItems, formatDuration, onExportExcel, onExportPDF }
  }
}
</script>

<style scoped>
.video-result {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 24px;
  border: 1px solid rgba(251, 146, 60, 0.2);
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.result-header h3 {
  color: #fb923c;
  font-size: 18px;
  margin: 0;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.export-group {
  display: flex;
  gap: 6px;
}

.export-btn {
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
}

.xlsx-btn {
  background: rgba(52, 211, 153, 0.15);
  color: #34d399;
  border: 1px solid rgba(52, 211, 153, 0.3);
}
.xlsx-btn:hover { background: rgba(52, 211, 153, 0.25); }

.pdf-btn {
  background: rgba(251, 146, 60, 0.15);
  color: #fb923c;
  border: 1px solid rgba(251, 146, 60, 0.3);
}
.pdf-btn:hover { background: rgba(251, 146, 60, 0.25); }

.close-btn {
  background: none;
  border: none;
  color: var(--text-secondary);
  font-size: 16px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.close-btn:hover {
  background: var(--btn-ghost-hover-bg);
  color: var(--text-primary);
}

.stats-bar {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  padding: 16px;
  background: var(--bg-primary);
  border-radius: 12px;
  margin-bottom: 20px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 80px;
  flex: 1;
}

.stat-label {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 4px;
}

.stat-value {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}

.stat-value.highlight {
  color: #fb923c;
}

.chart-section {
  margin-bottom: 20px;
}

.chart-section h4 {
  color: var(--text-primary);
  font-size: 15px;
  margin-bottom: 12px;
}

.bar-chart {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.bar-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.bar-label {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 90px;
}

.cat-icon {
  font-size: 16px;
}

.cat-name {
  font-size: 13px;
  color: var(--text-primary);
  font-weight: 500;
}

.bar-track {
  flex: 1;
  height: 20px;
  background: var(--bg-primary);
  border-radius: 10px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 10px;
  transition: width 0.6s ease;
  min-width: 4px;
}

.bar-value {
  min-width: 60px;
  text-align: right;
}

.bar-value .count {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}

.bar-value .percent {
  font-size: 12px;
  color: var(--text-muted);
  margin-left: 2px;
}

.category-cards {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.cat-card {
  background: var(--bg-hover);
  border-left: 4px solid;
  border-radius: 8px;
  padding: 14px;
}

.cat-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.cat-icon-lg {
  font-size: 20px;
}

.cat-name-lg {
  font-size: 14px;
  font-weight: 700;
  flex: 1;
}

.cat-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.cat-items {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.item-chip {
  background: var(--bg-hover);
  border: 1px solid var(--border-accent);
  padding: 3px 10px;
  border-radius: 20px;
  font-size: 12px;
  color: var(--text-primary);
}

.item-chip small {
  color: var(--text-muted);
  margin-left: 3px;
}

.timeline-section {
  margin-bottom: 20px;
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.timeline-header h4 {
  color: var(--text-primary);
  font-size: 15px;
  margin: 0;
}

.timeline-count {
  font-size: 12px;
  color: var(--text-muted);
}

.timeline-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 400px;
  overflow-y: auto;
}

.timeline-item {
  display: flex;
  gap: 14px;
  padding: 10px 14px;
  background: var(--bg-hover);
  border-radius: 8px;
  transition: background 0.2s;
}

.timeline-item:hover {
  background: var(--bg-hover);
}

.time-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 70px;
}

.time-badge {
  font-family: monospace;
  font-size: 13px;
  font-weight: 600;
  color: #fb923c;
  background: rgba(251, 146, 60, 0.1);
  padding: 2px 8px;
  border-radius: 4px;
}

.frame-no {
  font-size: 11px;
  color: var(--text-dim);
  margin-top: 2px;
}

.detect-col {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  flex: 1;
}

.detect-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border: 1px solid;
  border-radius: 6px;
  font-size: 12px;
  background: var(--bg-hover);
}

.detect-cat {
  font-weight: 600;
  font-size: 11px;
}

.detect-name {
  color: var(--text-primary);
}

.detect-conf {
  color: var(--text-muted);
  font-family: monospace;
}

.load-more-btn {
  display: block;
  width: 100%;
  margin-top: 12px;
  padding: 10px;
  background: rgba(251, 146, 60, 0.1);
  border: 1px solid rgba(251, 146, 60, 0.2);
  color: #fb923c;
  border-radius: 8px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}

.load-more-btn:hover {
  background: rgba(251, 146, 60, 0.2);
}

.empty-result {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.empty-hint {
  font-size: 12px;
  color: var(--text-dim);
  margin-top: 8px;
}

.actions {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}

.btn {
  border: none;
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.new-btn {
  background: linear-gradient(135deg, #fb923c, #f97316);
  color: white;
}

.new-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(251, 146, 60, 0.3);
}

@media (max-width: 768px) {
  .category-cards {
    grid-template-columns: 1fr;
  }
  .stats-bar {
    gap: 10px;
  }
  .stat-item {
    min-width: 60px;
  }
}
</style>
