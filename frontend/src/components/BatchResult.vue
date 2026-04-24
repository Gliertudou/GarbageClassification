<template>
  <div class="batch-result" ref="resultRef">
    <div class="result-header">
      <h3>📂 批量检测结果</h3>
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
        <span class="stat-label">图片总数</span>
        <span class="stat-value">{{ result.total_files }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">检测成功</span>
        <span class="stat-value ok">{{ result.success_count }}</span>
      </div>
      <div class="stat-item" v-if="result.fail_count > 0">
        <span class="stat-label">检测失败</span>
        <span class="stat-value err">{{ result.fail_count }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">识别物品</span>
        <span class="stat-value highlight">{{ result.total_count }}</span>
      </div>
    </div>

    <div class="summary-section" v-if="categoryList.length > 0">
      <h4>📊 分类汇总</h4>
      <div class="summary-chips">
        <div v-for="cat in categoryList" :key="cat.key" class="summary-chip" :style="{ borderColor: cat.color }">
          <span class="chip-icon">{{ cat.icon }}</span>
          <span class="chip-name" :style="{ color: cat.color }">{{ cat.name }}</span>
          <span class="chip-count">{{ cat.count }}</span>
        </div>
      </div>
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

    <div class="cards-section">
      <h4>🖼️ 逐图详情</h4>
      <div class="result-cards">
        <div v-for="(item, idx) in result.results" :key="idx" class="result-card"
             :class="{ 'card-error': item.error }">
          <div class="card-header">
            <span class="card-filename" :title="item.filename">📄 {{ item.filename }}</span>
            <span class="card-count" v-if="!item.error">{{ item.total_count }} 项</span>
            <span class="card-err-badge" v-else>失败</span>
          </div>
          <div class="card-body" v-if="item.error">
            <div class="error-msg">⚠️ {{ item.error }}</div>
          </div>
          <div class="card-body" v-else>
            <div class="card-tags">
              <span v-for="(det, di) in item.detections" :key="di" class="detect-tag"
                :style="{ borderColor: det.category_info?.color || '#666' }">
                <span class="tag-cat" :style="{ color: det.category_info?.color }">
                  {{ det.category_info?.icon }} {{ det.category_info?.name }}
                </span>
                <span class="tag-name">{{ det.class_name_zh }}</span>
                <span class="tag-conf">{{ (det.confidence * 100).toFixed(1) }}%</span>
              </span>
            </div>
            <div class="card-summary" v-if="item.category_summary">
              <span v-for="(cat, key) in item.category_summary" :key="key" class="mini-chip"
                :style="{ color: cat.color }">
                {{ cat.icon }} {{ cat.count }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="actions">
      <button class="btn new-btn" @click="$emit('close')">📂 新的批量检测</button>
    </div>
  </div>
</template>

<script>
import { computed, ref } from 'vue'
import { exportBatchExcel, exportBatchPDF } from '../exportUtils'

export default {
  name: 'BatchResult',
  props: {
    result: { type: Object, required: true }
  },
  emits: ['close'],
  setup(props) {
    const resultRef = ref(null)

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

    function onExportExcel() {
      exportBatchExcel(props.result)
    }

    async function onExportPDF() {
      await exportBatchPDF(props.result, resultRef.value)
    }

    return { resultRef, categoryList, onExportExcel, onExportPDF }
  }
}
</script>

<style scoped>
.batch-result {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 24px;
  border: 1px solid rgba(167, 139, 250, 0.2);
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.result-header h3 {
  color: #a78bfa;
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
.close-btn:hover { background: var(--btn-ghost-hover-bg); color: var(--text-primary); }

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

.stat-label { font-size: 12px; color: var(--text-muted); margin-bottom: 4px; }
.stat-value { font-size: 18px; font-weight: 700; color: var(--text-primary); }
.stat-value.ok { color: #34d399; }
.stat-value.err { color: #f87171; }
.stat-value.highlight { color: #a78bfa; }

.summary-section { margin-bottom: 20px; }
.summary-section h4 { color: var(--text-primary); font-size: 15px; margin-bottom: 12px; }

.summary-chips {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.summary-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border: 1px solid;
  border-radius: 20px;
  background: var(--bg-hover);
}

.chip-icon { font-size: 16px; }
.chip-name { font-size: 13px; font-weight: 600; }
.chip-count { font-size: 16px; font-weight: 700; color: var(--text-primary); }

.bar-chart { display: flex; flex-direction: column; gap: 10px; }
.bar-row { display: flex; align-items: center; gap: 12px; }
.bar-label { display: flex; align-items: center; gap: 6px; min-width: 90px; }
.cat-icon { font-size: 16px; }
.cat-name { font-size: 13px; color: var(--text-primary); font-weight: 500; }

.bar-track {
  flex: 1;
  height: 18px;
  background: var(--bg-primary);
  border-radius: 9px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 9px;
  transition: width 0.6s ease;
  min-width: 4px;
}

.bar-value { min-width: 60px; text-align: right; }
.bar-value .count { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.bar-value .percent { font-size: 12px; color: var(--text-muted); margin-left: 2px; }

.cards-section { margin-bottom: 20px; }
.cards-section h4 { color: var(--text-primary); font-size: 15px; margin-bottom: 12px; }

.result-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 12px;
  max-height: 500px;
  overflow-y: auto;
}

.result-card {
  background: var(--bg-hover);
  border: 1px solid var(--border-default);
  border-radius: 10px;
  padding: 14px;
  transition: border-color 0.2s;
}

.result-card:hover { border-color: #a78bfa; }
.result-card.card-error { border-color: rgba(248, 113, 113, 0.3); }

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.card-filename {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  max-width: 200px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.card-count {
  font-size: 12px;
  color: #a78bfa;
  font-weight: 600;
}

.card-err-badge {
  font-size: 11px;
  color: #f87171;
  background: rgba(248, 113, 113, 0.1);
  padding: 2px 8px;
  border-radius: 4px;
}

.card-body { min-height: 20px; }

.error-msg {
  font-size: 12px;
  color: #f87171;
  padding: 8px;
  background: rgba(248, 113, 113, 0.05);
  border-radius: 6px;
}

.card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.detect-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 8px;
  border: 1px solid;
  border-radius: 5px;
  font-size: 11px;
  background: var(--bg-hover);
}

.tag-cat { font-weight: 600; font-size: 10px; }
.tag-name { color: var(--text-primary); }
.tag-conf { color: var(--text-muted); font-family: monospace; }

.card-summary {
  display: flex;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.mini-chip { font-size: 12px; font-weight: 500; }

.actions { display: flex; justify-content: center; margin-top: 16px; }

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
  background: linear-gradient(135deg, #a78bfa, #8b5cf6);
  color: white;
}

.new-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(167, 139, 250, 0.3);
}

@media (max-width: 768px) {
  .result-cards {
    grid-template-columns: 1fr;
  }
}
</style>
