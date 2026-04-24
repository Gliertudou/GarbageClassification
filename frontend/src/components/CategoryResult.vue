﻿<template>
  <div class="category-result" ref="resultRef">
    <div class="result-header-row">
      <h3>🏷️ 分类结果</h3>
      <div class="export-group">
        <button class="export-btn xlsx-btn" @click="onExportExcel" title="导出Excel">📊 Excel</button>
        <button class="export-btn pdf-btn" @click="onExportPDF" title="导出PDF">📄 PDF</button>
      </div>
    </div>
    <div class="summary-bar">
      <span>识别结果共 <strong>{{ total }}</strong> 个候选类别</span>
    </div>
    <div class="category-grid">
      <div
        v-for="(cat, key) in summary"
        :key="key"
        class="category-card"
        :style="{ '--cat-color': cat.color }"
      >
        <div class="cat-icon">{{ cat.icon }}</div>
        <div class="cat-info">
          <div class="cat-name">{{ cat.name }}</div>
          <div class="cat-count">{{ cat.count }} 项</div>
          <div class="cat-desc">{{ cat.description }}</div>
        </div>
        <div class="cat-items">
          <span v-for="(item, idx) in cat.items" :key="idx" class="item-tag"
            :class="{ 'top-result': idx === 0 && total > 1 }">
            {{ item.name_zh }}
            <small>{{ (item.confidence * 100).toFixed(1) }}%</small>
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'
import { exportImageExcel, exportImagePDF } from '../exportUtils'

export default {
  name: 'CategoryResult',
  props: {
    summary: { type: Object, default: () => ({}) },
    total: { type: Number, default: 0 },
    fullResult: { type: Object, default: null }
  },
  setup(props) {
    const resultRef = ref(null)
    const exportError = ref('')

    function getResult() {
      return props.fullResult || { category_summary: props.summary, total_count: props.total, detections: [] }
    }

    function onExportExcel() {
      try {
        exportImageExcel(getResult())
      } catch (e) {
        exportError.value = '导出Excel失败'
        setTimeout(() => { exportError.value = '' }, 3000)
      }
    }

    async function onExportPDF() {
      try {
        await exportImagePDF(getResult(), resultRef.value)
      } catch (e) {
        exportError.value = '导出PDF失败'
        setTimeout(() => { exportError.value = '' }, 3000)
      }
    }

    return { resultRef, exportError, onExportExcel, onExportPDF }
  }
}
</script>

<style scoped>
.category-result {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 20px;
  border: 1px solid var(--card-border);
}

.result-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

h3 {
  color: var(--accent-blue);
  margin: 0;
  font-size: 16px;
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
  color: var(--accent-green);
  border: 1px solid rgba(52, 211, 153, 0.3);
}

.xlsx-btn:hover { background: rgba(52, 211, 153, 0.25); }

.pdf-btn {
  background: rgba(251, 146, 60, 0.15);
  color: var(--accent-orange);
  border: 1px solid rgba(251, 146, 60, 0.3);
}

.pdf-btn:hover { background: rgba(251, 146, 60, 0.25); }

.summary-bar {
  padding: 10px 16px;
  background: rgba(56, 189, 248, 0.08);
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 14px;
  color: var(--text-secondary);
}

.summary-bar strong {
  color: var(--accent-blue);
  font-size: 18px;
}

.category-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.category-card {
  background: var(--bg-hover);
  border-left: 4px solid var(--cat-color);
  border-radius: 8px;
  padding: 16px;
}

.cat-icon {
  font-size: 24px;
  float: left;
  margin-right: 12px;
}

.cat-info {
  margin-bottom: 10px;
}

.cat-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--cat-color);
}

.cat-count {
  font-size: 13px;
  color: var(--text-secondary);
}

.cat-desc {
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

.cat-items {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.item-tag {
  background: var(--bg-hover);
  border: 1px solid var(--border-accent);
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 12px;
  color: var(--text-primary);
}

.item-tag.top-result {
  background: rgba(56, 189, 248, 0.15);
  border-color: rgba(56, 189, 248, 0.3);
  color: var(--accent-blue);
  font-weight: 600;
}

.item-tag small {
  color: var(--text-muted);
  margin-left: 4px;
}

.item-tag.top-result small {
  color: #7dd3fc;
}
</style>
