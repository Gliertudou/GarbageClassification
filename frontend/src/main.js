// 应用入口文件
// 创建Vue应用实例并挂载到DOM

// 导入Vue的createApp函数
import { createApp } from 'vue'
// 导入根组件
import App from './App.vue'
// 导入路由配置
import router from './router'

// 创建Vue应用实例，使用路由，挂载到#app元素
createApp(App).use(router).mount('#app')
