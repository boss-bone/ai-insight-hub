<template>
  <div class="app">
    <header class="topbar">
      <div class="topbar-inner">
        <div class="logo" @click="$router.push('/')">
          <span class="logo-mark">AI</span>
          <span>AI 洞察站</span>
          <span class="badge">Insight Hub</span>
        </div>
        <div class="topbar-actions">
          <span class="status-chip" v-if="meta">
            <span class="dot" :class="{ degraded: degraded, pending: loading }"></span>
            {{ statusText }}
          </span>
          <span class="status-chip" v-if="meta?.llm_mode === 'mock'" title="未配置 DEEPSEEK_API_KEY，当前为离线模拟内容">
            ⚡ 模拟模式
          </span>
        </div>
      </div>
    </header>

    <div class="notif-bar" v-if="meta?.notification && !notifDismissed">
      <span>🔔 <b>{{ meta.notification.message }}</b>
        <template v-if="meta.notification.new_count"> · 更新 {{ meta.notification.new_count }} 条</template>
        <template v-if="meta.notification.source_count"> · 来自 {{ meta.notification.source_count }} 个数据源</template>
        · 最近更新 {{ fmtTime(meta.notification.created_at) }}</span>
      <button class="close" @click="dismissNotif">✕</button>
    </div>

    <router-view @loaded="onLoaded" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from './api'

const meta = ref(null)
const notifDismissed = ref(false)
const loading = ref(false)

const degraded = computed(() =>
  (meta.value?.sources_status || []).some(s => s.last_status === 'degraded')
)
const statusText = computed(() => {
  if (loading.value) return '采集中…'
  if (degraded.value) return '部分数据源降级'
  return '数据源正常'
})

function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  return d.toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

function dismissNotif() {
  notifDismissed.value = true
  api.markNotifRead().catch(() => {})
}

async function onLoaded() {
  meta.value = await api.meta().catch(() => meta.value)
  loading.value = false
}

onMounted(onLoaded)
</script>
