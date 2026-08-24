<template>
  <div class="panel qa-box">
    <div class="panel-title">🤖 问问 Agent
      <span style="font-size:12px;font-weight:400;color:var(--text-3)">基于本条资讯解读</span>
    </div>
    <div class="qa-body" ref="bodyEl">
      <div v-if="!messages.length" class="msg assistant">
        <span class="avatar">🤖</span>
        <span class="bubble">你好！我是本条资讯的 AI 解读助手。可以用大白话问我任何问题，比如「这件事对做 SaaS 产品有什么影响？」</span>
      </div>
      <div v-for="(m, i) in messages" :key="i" class="msg" :class="m.role">
        <span class="avatar">{{ m.role === 'user' ? '👤' : '🤖' }}</span>
        <span class="bubble">{{ m.content }}</span>
      </div>
      <div v-if="loading" class="msg assistant">
        <span class="avatar">🤖</span>
        <span class="bubble">思考中…</span>
      </div>
    </div>
    <form class="qa-input" @submit.prevent="send">
      <input v-model="question" placeholder="用大白话问一个关于这条资讯的问题…" :disabled="loading" />
      <button class="btn-primary" :disabled="loading || !question.trim()">发送</button>
    </form>
    <div class="qa-hint">💡 回答末尾有追问建议；超出文章范围时 Agent 会诚实告知</div>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import { api } from '../api'

const props = defineProps({
  item: { type: Object, required: true },
})
const messages = ref([])
const question = ref('')
const loading = ref(false)
const bodyEl = ref(null)

// 恢复历史会话（后端返回的 conversation 字段）
watch(() => props.item, (v) => {
  if (v?.conversation?.length) messages.value = v.conversation
}, { immediate: true })

async function send() {
  const q = question.value.trim()
  if (!q || loading.value) return
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true
  scrollBottom()
  try {
    const res = await api.ask(props.item.id, q, messages.value.slice(0, -1))
    messages.value = res.conversation
  } catch (e) {
    messages.value.push({ role: 'assistant', content: `❌ ${e.message}` })
  } finally {
    loading.value = false
    scrollBottom()
  }
}

function scrollBottom() {
  nextTick(() => {
    if (bodyEl.value) bodyEl.value.scrollTop = bodyEl.value.scrollHeight
  })
}
</script>
