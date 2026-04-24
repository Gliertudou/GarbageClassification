// 路由配置模块
// 定义应用的路由规则

import { createRouter, createWebHistory } from 'vue-router'
// 导入页面组件
import HomePage from './components/HomePage.vue'
import SystemSettings from './components/SystemSettings.vue'

// 路由配置
const routes = [
  {
    path: '/',           // 首页路径
    name: 'Home',        // 路由名称
    component: HomePage  // 对应组件
  },
  {
    path: '/management',  // 设置页面路径
    name: 'Management',   // 路由名称
    component: SystemSettings  // 对应组件
  }
]

// 创建路由实例
const router = createRouter({
  history: createWebHistory(),  // 使用HTML5 history模式
  routes  // 路由规则
})

// 导出路由实例
export default router
