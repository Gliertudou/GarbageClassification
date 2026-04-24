﻿﻿<template>
  <div class="settings-page">
    <div class="settings-header">
      <h2>⚙️ 系统设置</h2>
      <p>管理后端服务配置参数</p>
    </div>

    <div class="status-card" :class="healthStatus">
      <div class="status-indicator">
        <span class="status-dot"></span>
        <span class="status-text">{{ healthStatus === 'ok' ? '后端运行正常' : healthStatus === 'loading' ? '检测中...' : '后端连接失败' }}</span>
      </div>
      <div class="status-detail" v-if="healthInfo">
        <span v-if="healthInfo.model_loaded">✅ 模型已加载</span>
        <span v-else>⚠️ 模型未加载</span>
      </div>
      <button class="refresh-btn" @click="fetchHealth" :disabled="healthLoading">🔄 刷新状态</button>
    </div>

    <div class="config-card">
      <h3>📋 配置参数</h3>
      <div class="form-group">
        <label for="port">服务端口</label>
        <input id="port" type="number" v-model.number="form.port" min="1024" max="65535" />
        <span class="hint">范围: 1024-65535，修改后需重启后端生效</span>
      </div>
      <div class="form-group">
        <label for="conf_thres">置信度阈值</label>
        <input id="conf_thres" type="number" v-model.number="form.conf_thres" min="0.01" max="1.0" step="0.01" />
        <span class="hint">范围: 0.01-1.0，检测结果的最低置信度</span>
      </div>
      <div class="form-group">
        <label for="iou_thres">IOU 阈值</label>
        <input id="iou_thres" type="number" v-model.number="form.iou_thres" min="0.01" max="1.0" step="0.01" />
        <span class="hint">范围: 0.01-1.0，重叠框过滤阈值</span>
      </div>
      <div class="form-group">
        <label for="model_path">模型文件路径</label>
        <input id="model_path" type="text" v-model="form.model_path" placeholder="models/best.pt" />
        <span class="hint">相对于后端目录的模型文件路径</span>
      </div>

      <div class="actions">
        <button class="btn save-btn" @click="saveConfig" :disabled="saving">
          {{ saving ? '保存中...' : '💾 保存配置' }}
        </button>
        <button class="btn restart-btn" @click="confirmRestart" :disabled="restarting">
          {{ restarting ? '重启中...' : '🔄 重启后端' }}
        </button>
      </div>
    </div>

    <transition name="fade">
      <div class="message success" v-if="message" :class="messageType">
        {{ message }}
      </div>
    </transition>

    <div class="confirm-overlay" v-if="showConfirm" @click.self="showConfirm = false">
      <div class="confirm-dialog">
        <div class="confirm-icon">⚠️</div>
        <h3>确认重启后端？</h3>
        <p>重启后端将暂时中断所有服务，包括正在进行的检测任务。</p>
        <div class="confirm-actions">
          <button class="btn cancel-btn" @click="showConfirm = false">取消</button>
          <button class="btn confirm-btn" @click="doRestart">确认重启</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { getConfig, updateConfig, restartBackend, checkHealth } from '../api'

export default {
  name: 'SystemSettings',
  setup() {
    const form = reactive({
      port: 5000,
      conf_thres: 0.25,
      iou_thres: 0.45,
      model_path: 'models/best.pt'
    })

    const healthStatus = ref('loading')
    const healthInfo = ref(null)
    const healthLoading = ref(false)
    const saving = ref(false)
    const restarting = ref(false)
    const message = ref('')
    const messageType = ref('success')
    const showConfirm = ref(false)
    const timers = []

    async function fetchHealth() {
      healthLoading.value = true
      healthStatus.value = 'loading'
      try {
        const data = await checkHealth()
        healthInfo.value = data
        healthStatus.value = data.status === 'ok' ? 'ok' : 'error'
      } catch {
        healthInfo.value = null
        healthStatus.value = 'error'
      } finally {
        healthLoading.value = false
      }
    }

    async function fetchConfig() {
      try {
        const data = await getConfig()
        Object.assign(form, data)
      } catch (e) {
        showMessage('加载配置失败: ' + (e.message || '未知错误'), 'error')
      }
    }

    async function saveConfig() {
      saving.value = true
      try {
        const data = await updateConfig({ ...form })
        showMessage(data.message || '配置保存成功', 'success')
      } catch (e) {
        const errData = e.response?.data
        if (errData?.details) {
          showMessage('校验失败: ' + errData.details.join('; '), 'error')
        } else {
          showMessage('保存失败: ' + (errData?.error || e.message), 'error')
        }
      } finally {
        saving.value = false
      }
    }

    function confirmRestart() {
      showConfirm.value = true
    }

    async function doRestart() {
      showConfirm.value = false
      restarting.value = true
      try {
        const data = await restartBackend()
        showMessage(data.message || '后端正在重启...', 'success')
        timers.push(setTimeout(() => {
          fetchHealth()
        }, 5000))
      } catch (e) {
        showMessage('重启请求失败: ' + (e.message || '未知错误'), 'error')
      } finally {
        timers.push(setTimeout(() => {
          restarting.value = false
        }, 3000))
      }
    }

    function showMessage(msg, type) {
      message.value = msg
      messageType.value = type
      timers.push(setTimeout(() => {
        message.value = ''
      }, 4000))
    }

    onMounted(() => {
      fetchConfig()
      fetchHealth()
    })

    onUnmounted(() => {
      timers.forEach(t => clearTimeout(t))
    })

    return {
      form, healthStatus, healthInfo, healthLoading,
      saving, restarting, message, messageType, showConfirm,
      fetchHealth, fetchConfig, saveConfig, confirmRestart, doRestart
    }
  }
}
</script>

<style scoped>
.settings-page {
  max-width: 680px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.settings-header h2 {
  font-size: 24px;
  color: var(--text-primary);
  margin-bottom: 6px;
}

.settings-header p {
  font-size: 14px;
  color: var(--text-secondary);
}

.status-card {
  background: var(--bg-secondary);
  border-radius: 12px;
  padding: 20px;
  border: 1px solid var(--card-border);
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.status-card.ok {
  border-color: rgba(52, 211, 153, 0.3);
}

.status-card.error {
  border-color: rgba(248, 113, 113, 0.3);
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--text-muted);
}

.status-card.ok .status-dot {
  background: #34d399;
  box-shadow: 0 0 8px rgba(52, 211, 153, 0.5);
}

.status-card.error .status-dot {
  background: #f87171;
  box-shadow: 0 0 8px rgba(248, 113, 113, 0.5);
}

.status-card.loading .status-dot {
  background: #fbbf24;
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.status-text {
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
}

.status-detail {
  font-size: 13px;
  color: var(--text-secondary);
}

.refresh-btn {
  margin-left: auto;
  background: rgba(56, 189, 248, 0.1);
  border: 1px solid var(--border-accent-strong);
  color: #38bdf8;
  padding: 6px 14px;
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.refresh-btn:hover:not(:disabled) {
  background: rgba(56, 189, 248, 0.2);
}

.refresh-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.config-card {
  background: var(--bg-secondary);
  border-radius: 12px;
  padding: 24px;
  border: 1px solid var(--card-border);
}

.config-card h3 {
  font-size: 16px;
  color: #38bdf8;
  margin-bottom: 20px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.form-group input {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-primary);
  border: 1px solid var(--border-default);
  border-radius: 8px;
  color: var(--text-primary);
  font-size: 14px;
  font-family: 'Noto Sans SC', monospace;
  transition: border-color 0.2s;
  outline: none;
}

.form-group input:focus {
  border-color: #38bdf8;
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.15);
}

.form-group input::placeholder {
  color: var(--text-dim);
}

.hint {
  display: block;
  font-size: 12px;
  color: var(--text-muted);
  margin-top: 4px;
}

.actions {
  display: flex;
  gap: 12px;
  margin-top: 24px;
}

.btn {
  padding: 10px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: none;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.save-btn {
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  color: white;
}

.save-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(56, 189, 248, 0.3);
}

.restart-btn {
  background: rgba(251, 191, 36, 0.15);
  border: 1px solid rgba(251, 191, 36, 0.3);
  color: #fbbf24;
}

.restart-btn:hover:not(:disabled) {
  background: rgba(251, 191, 36, 0.25);
}

.message {
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 14px;
  text-align: center;
}

.message.success {
  background: rgba(52, 211, 153, 0.1);
  border: 1px solid rgba(52, 211, 153, 0.3);
  color: #34d399;
}

.message.error {
  background: rgba(248, 113, 113, 0.1);
  border: 1px solid rgba(248, 113, 113, 0.3);
  color: #f87171;
}

.confirm-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--overlay-bg);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(4px);
}

.confirm-dialog {
  background: var(--bg-secondary);
  border-radius: 16px;
  padding: 32px;
  max-width: 400px;
  width: 90%;
  text-align: center;
  border: 1px solid rgba(251, 191, 36, 0.3);
  animation: dialogIn 0.2s ease;
}

@keyframes dialogIn {
  from { opacity: 0; transform: scale(0.9); }
  to { opacity: 1; transform: scale(1); }
}

.confirm-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.confirm-dialog h3 {
  font-size: 18px;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.confirm-dialog p {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 24px;
  line-height: 1.6;
}

.confirm-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.cancel-btn {
  background: var(--btn-neutral-bg);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
}

.cancel-btn:hover {
  background: var(--btn-neutral-bg-hover);
  color: var(--text-primary);
}

.confirm-btn {
  background: rgba(248, 113, 113, 0.2);
  border: 1px solid rgba(248, 113, 113, 0.3);
  color: #f87171;
}

.confirm-btn:hover {
  background: rgba(248, 113, 113, 0.3);
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
