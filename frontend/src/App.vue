<template>
  <!-- 应用主容器 -->
  <div class="app">
    <!-- 页头部分 -->
    <header class="header">
      <div class="header-content">
        <h1 class="title">♻️ 智能垃圾分类检测系统</h1>
        <p class="subtitle">基于ConvNeXt深度学习模型 · 200+种垃圾精细识别 · 四大类自动归类</p>
      </div>
      <div class="nav-row">
        <!-- 导航菜单 -->
        <nav class="nav">
          <router-link to="/" class="nav-link" active-class="nav-active">🏠 首页</router-link>
          <router-link to="/management" class="nav-link" active-class="nav-active">⚙️ 设置</router-link>
        </nav>
        <!-- 主题切换器 -->
        <div class="theme-switcher">
          <button class="theme-btn" @click="cycleTheme" :title="themeTooltip">
            <span class="theme-icon">{{ themeIcon }}</span>
          </button>
        </div>
      </div>
    </header>

    <!-- 主内容区域 -->
    <main class="main">
      <!-- 路由视图 -->
      <router-view></router-view>
    </main>

    <!-- 页脚部分 -->
    <footer class="footer">
      <p>智能垃圾分类检测系统 · 基于ConvNeXt + PyTorch</p>
    </footer>
  </div>
</template>

<script>
// 导入Vue组合式API
import { ref, computed, onMounted, onUnmounted } from 'vue'
// 导入主题管理相关函数
import { THEMES, getStoredTheme, setStoredTheme, resolveTheme, applyTheme, watchSystemTheme, stopWatching } from './theme'

export default {
  name: 'App',
  setup() {
    // 主题偏好状态
    const preference = ref(THEMES.DARK)
    // 解析后的主题状态
    const resolved = ref(THEMES.DARK)

    // 主题图标计算属性
    const themeIcon = computed(() => {
      if (preference.value === THEMES.LIGHT) return '☀️'
      if (preference.value === THEMES.DARK) return '🌙'
      return '💻'
    })

    // 主题提示计算属性
    const themeTooltip = computed(() => {
      if (preference.value === THEMES.LIGHT) return '浅色模式（点击切换）'
      if (preference.value === THEMES.DARK) return '深色模式（点击切换）'
      return '跟随系统（点击切换）'
    })

    // 设置主题函数
    function setTheme(pref) {
      preference.value = pref
      resolved.value = resolveTheme(pref)
      applyTheme(resolved.value)
      setStoredTheme(pref)

      if (pref === THEMES.SYSTEM) {
        // 监听系统主题变化
        watchSystemTheme((r) => {
          resolved.value = r
          applyTheme(r)
        })
      } else {
        // 停止监听系统主题
        stopWatching()
      }
    }

    // 切换主题函数
    function cycleTheme() {
      const order = [THEMES.DARK, THEMES.LIGHT, THEMES.SYSTEM]
      const idx = order.indexOf(preference.value)
      const next = order[(idx + 1) % order.length]
      setTheme(next)
    }

    // 组件挂载时
    onMounted(() => {
      const stored = getStoredTheme()
      setTheme(stored)
    })

    // 组件卸载时
    onUnmounted(() => {
      stopWatching()
    })

    return { preference, resolved, themeIcon, themeTooltip, cycleTheme }
  }
}
</script>

<style>
/* 导入中文字体 */
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

/* 深色主题变量 */
:root,
[data-theme="dark"] {
  --bg-primary: #0f172a;
  --bg-secondary: #1e293b;
  --bg-tertiary: #334155;
  --bg-hover: rgba(255, 255, 255, 0.05);
  --bg-active: rgba(56, 189, 248, 0.1);

  --text-primary: #e2e8f0;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  --text-dim: #475569;

  --border-default: #334155;
  --border-accent: rgba(56, 189, 248, 0.15);
  --border-accent-strong: rgba(56, 189, 248, 0.2);

  --accent-blue: #38bdf8;
  --accent-green: #34d399;
  --accent-orange: #fb923c;
  --accent-purple: #a78bfa;
  --accent-red: #f87171;

  --card-bg: #1e293b;
  --card-border: rgba(56, 189, 248, 0.15);
  --input-bg: #0f172a;
  --input-border: #334155;

  --scrollbar-track: #1e293b;
  --scrollbar-thumb: #475569;
  --scrollbar-thumb-hover: #64748b;

  --header-bg: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
  --title-gradient: linear-gradient(135deg, #38bdf8, #34d399, #a78bfa);

  --shadow-card: none;
  --overlay-bg: rgba(0, 0, 0, 0.6);
  --overlay-bg-strong: rgba(0, 0, 0, 0.85);

  --btn-ghost-hover-bg: rgba(255, 255, 255, 0.1);
  --btn-neutral-bg: rgba(100, 116, 139, 0.2);
  --btn-neutral-bg-hover: rgba(100, 116, 139, 0.3);

  --video-bg: #000;
  --modal-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  --toast-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

/* 浅色主题变量 */
[data-theme="light"] {
  --bg-primary: #f8fafc;
  --bg-secondary: #ffffff;
  --bg-tertiary: #e2e8f0;
  --bg-hover: rgba(0, 0, 0, 0.04);
  --bg-active: rgba(56, 189, 248, 0.08);

  --text-primary: #0f172a;
  --text-secondary: #475569;
  --text-muted: #94a3b8;
  --text-dim: #cbd5e1;

  --border-default: #e2e8f0;
  --border-accent: rgba(56, 189, 248, 0.25);
  --border-accent-strong: rgba(56, 189, 248, 0.35);

  --accent-blue: #0284c7;
  --accent-green: #059669;
  --accent-orange: #ea580c;
  --accent-purple: #7c3aed;
  --accent-red: #dc2626;

  --card-bg: #ffffff;
  --card-border: rgba(56, 189, 248, 0.2);
  --input-bg: #f1f5f9;
  --input-border: #cbd5e1;

  --scrollbar-track: #f1f5f9;
  --scrollbar-thumb: #cbd5e1;
  --scrollbar-thumb-hover: #94a3b8;

  --header-bg: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
  --title-gradient: linear-gradient(135deg, #0284c7, #059669, #7c3aed);

  --shadow-card: 0 1px 3px rgba(0, 0, 0, 0.08), 0 1px 2px rgba(0, 0, 0, 0.06);
  --overlay-bg: rgba(0, 0, 0, 0.4);
  --overlay-bg-strong: rgba(0, 0, 0, 0.6);

  --btn-ghost-hover-bg: rgba(0, 0, 0, 0.06);
  --btn-neutral-bg: rgba(100, 116, 139, 0.1);
  --btn-neutral-bg-hover: rgba(100, 116, 139, 0.18);

  --video-bg: #000;
  --modal-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  --toast-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
}

/* 全局样式重置 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

/* 滚动条样式 */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: var(--scrollbar-track);
}

::-webkit-scrollbar-thumb {
  background: var(--scrollbar-thumb);
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--scrollbar-thumb-hover);
}

/* 基础样式 */
body {
  font-family: 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
  background: var(--bg-primary);
  color: var(--text-primary);
  min-height: 100vh;
  transition: background 0.3s ease, color 0.3s ease;
}

/* 应用容器 */
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 页头样式 */
.header {
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-accent-strong);
  padding: 24px 32px;
  text-align: center;
  transition: background 0.3s ease;
}

.header-content {
  margin-bottom: 16px;
}

.title {
  font-size: 28px;
  font-weight: 700;
  background: var(--title-gradient);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 6px;
}

.subtitle {
  font-size: 14px;
  color: var(--text-secondary);
  font-weight: 300;
}

/* 导航行 */
.nav-row {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
}

.nav {
  display: flex;
  justify-content: center;
  gap: 8px;
}

/* 导航链接 */
.nav-link {
  padding: 8px 20px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.nav-link:hover {
  color: var(--text-primary);
  background: var(--bg-hover);
}

/* 激活状态 */
.nav-active {
  color: var(--accent-blue);
  background: var(--bg-active);
  border-color: var(--border-accent-strong);
}

/* 主题切换器 */
.theme-switcher {
  position: absolute;
  right: 32px;
}

.theme-btn {
  background: var(--bg-hover);
  border: 1px solid var(--border-default);
  border-radius: 8px;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
}

.theme-btn:hover {
  background: var(--bg-active);
  border-color: var(--border-accent-strong);
}

.theme-icon {
  font-size: 18px;
}

/* 主内容区域 */
.main {
  flex: 1;
  max-width: 1200px;
  width: 100%;
  margin: 0 auto;
  padding: 32px 24px;
}

/* 页脚 */
.footer {
  text-align: center;
  padding: 20px;
  color: var(--text-dim);
  font-size: 13px;
  border-top: 1px solid var(--border-accent);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .title {
    font-size: 22px;
  }
  .theme-switcher {
    position: static;
  }
  .nav-row {
    flex-wrap: wrap;
  }
}
</style>
