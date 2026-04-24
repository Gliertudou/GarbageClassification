﻿<template>
  <div class="category-guide">
    <h3>📚 垃圾分类指南</h3>
    <div class="guide-grid">
      <div class="guide-card kitchen">
        <div class="guide-header">
          <span class="guide-icon">🍃</span>
          <span class="guide-title">厨余垃圾</span>
        </div>
        <div class="guide-body">
          <p class="guide-desc">食材废料、剩饭剩菜、过期食品、瓜皮果核等易腐的生物质废弃物</p>
          <div class="guide-examples">
            <span v-for="item in kitchenExamples" :key="item" class="example-tag">{{ item }}</span>
          </div>
        </div>
      </div>

      <div class="guide-card recyclable">
        <div class="guide-header">
          <span class="guide-icon">♻️</span>
          <span class="guide-title">可回收物</span>
        </div>
        <div class="guide-body">
          <p class="guide-desc">适宜回收利用和资源化利用的生活废弃物</p>
          <div class="guide-examples">
            <span v-for="item in recyclableExamples" :key="item" class="example-tag">{{ item }}</span>
          </div>
        </div>
      </div>

      <div class="guide-card other">
        <div class="guide-header">
          <span class="guide-icon">🗑️</span>
          <span class="guide-title">其他垃圾</span>
        </div>
        <div class="guide-body">
          <p class="guide-desc">除可回收物、有害垃圾、厨余垃圾以外的其他生活废弃物</p>
          <div class="guide-examples">
            <span v-for="item in otherExamples" :key="item" class="example-tag">{{ item }}</span>
          </div>
        </div>
      </div>

      <div class="guide-card hazardous">
        <div class="guide-header">
          <span class="guide-icon">☠️</span>
          <span class="guide-title">有害垃圾</span>
        </div>
        <div class="guide-body">
          <p class="guide-desc">对人体健康或自然环境造成直接或潜在危害的废弃物</p>
          <div class="guide-examples">
            <span v-for="item in hazardousExamples" :key="item" class="example-tag">{{ item }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
const kitchenExamples = ['苹果', '香蕉', '剩饭', '蛋壳', '茶叶', '骨头', '菜叶', '果皮', '面包', '薯片']
const recyclableExamples = ['塑料瓶', '玻璃瓶', '纸箱', '易拉罐', '衣服', '书本', '饮料瓶', '手机', '键盘', '水杯']
const otherExamples = ['餐巾纸', '烟蒂', '塑料袋', '口罩', '湿纸巾', '一次性杯子', '牙签', '创可贴', '打火机', '卫生纸']
const hazardousExamples = ['电池', '灯泡', '温度计', '药片', '指甲油', '杀虫剂', '药瓶', '纽扣电池', '蓄电池', '药膏']

export default {
  name: 'CategoryGuide',
  setup() {
    return { kitchenExamples, recyclableExamples, otherExamples, hazardousExamples }
  }
}
</script>

<style scoped>
.category-guide {
  margin-top: 32px;
}

h3 {
  color: var(--accent-blue);
  margin-bottom: 16px;
  font-size: 16px;
}

.guide-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.guide-card {
  background: var(--bg-secondary);
  border-radius: 12px;
  padding: 20px;
  border-top: 3px solid;
  transition: transform 0.2s;
}

.guide-card:hover {
  transform: translateY(-2px);
}

.guide-card.kitchen { border-top-color: var(--accent-green); }
.guide-card.recyclable { border-top-color: #1a9f3f; }
.guide-card.other { border-top-color: var(--text-muted); }
.guide-card.hazardous { border-top-color: var(--accent-red); }

.guide-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.guide-icon {
  font-size: 24px;
}

.guide-title {
  font-weight: 700;
  font-size: 15px;
}

.kitchen .guide-title { color: var(--accent-green); }
.recyclable .guide-title { color: #1a9f3f; }
.other .guide-title { color: var(--text-muted); }
.hazardous .guide-title { color: var(--accent-red); }

.guide-desc {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 10px;
  line-height: 1.5;
}

.guide-examples {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.example-tag {
  background: var(--bg-hover);
  border: 1px solid var(--border-accent);
  padding: 3px 8px;
  border-radius: 12px;
  font-size: 11px;
  color: var(--text-primary);
}

@media (max-width: 768px) {
  .guide-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
