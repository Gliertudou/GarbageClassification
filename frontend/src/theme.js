// 主题管理模块
// 处理主题切换、存储和系统主题检测

// 存储键名
const STORAGE_KEY = 'garbage_classify_theme'

// 主题常量
export const THEMES = {
  LIGHT: 'light',  // 浅色模式
  DARK: 'dark',    // 深色模式
  SYSTEM: 'system' // 跟随系统
}

// 获取存储的主题
export function getStoredTheme() {
  // 获取存储的主题偏好
  // 
  // Returns:
  //   主题偏好值
  try {
    return localStorage.getItem(STORAGE_KEY) || THEMES.DARK
  } catch {
    return THEMES.DARK
  }
}

// 存储主题偏好
export function setStoredTheme(theme) {
  // 存储主题偏好到localStorage
  // 
  // Args:
  //   theme: 主题偏好值
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch { }
}

// 获取系统主题
export function getSystemTheme() {
  // 获取系统主题偏好
  // 
  // Returns:
  //   系统主题（深色或浅色）
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? THEMES.DARK : THEMES.LIGHT
  }
  return THEMES.DARK
}

// 解析主题偏好
export function resolveTheme(preference) {
  // 解析主题偏好，处理系统主题
  // 
  // Args:
  //   preference: 主题偏好
  //   
  // Returns:
  //   解析后的主题
  if (preference === THEMES.SYSTEM) {
    return getSystemTheme()
  }
  return preference
}

// 应用主题
export function applyTheme(resolvedTheme) {
  // 应用主题到文档
  // 
  // Args:
  //   resolvedTheme: 解析后的主题
  if (typeof document === 'undefined') return
  document.documentElement.setAttribute('data-theme', resolvedTheme)
}

// 系统主题监听变量
let mediaQuery = null
let systemCallback = null

// 监听系统主题变化
export function watchSystemTheme(callback) {
  // 监听系统主题变化
  // 
  // Args:
  //   callback: 主题变化回调函数
  if (typeof window === 'undefined' || !window.matchMedia) return

  stopWatching()

  mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
  systemCallback = (e) => {
    callback(e.matches ? THEMES.DARK : THEMES.LIGHT)
  }
  mediaQuery.addEventListener('change', systemCallback)
}

// 停止监听系统主题
export function stopWatching() {
  // 停止监听系统主题变化
  if (mediaQuery && systemCallback) {
    mediaQuery.removeEventListener('change', systemCallback)
    mediaQuery = null
    systemCallback = null
  }
}
