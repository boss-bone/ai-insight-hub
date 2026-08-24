<template>
  <div class="page" v-if="item">
    <div class="detail-layout">
      <div class="detail-main">
        <div class="panel article-panel">
          <router-link to="/" class="back-link">← 返回列表</router-link>
          <h1 class="article-title">{{ item.title }}</h1>
          <div class="article-meta">
            <span class="cat-tag">{{ item.category }}</span>
            <span v-if="item.is_multi_source" class="multi-badge">多源整合 ×{{ item.source_ids.length }}</span>
            <span>🕒 {{ fmtTime(item.published_at) }}</span>
            <span>📌 {{ item.source_names.join('、') }}</span>
          </div>
          <div class="article-body" v-html="renderedBody"></div>
        </div>

        <div class="panel" style="margin-top:20px">
          <div class="panel-title">📎 原始来源</div>
          <div class="src-list">
            <div class="src-row" v-for="(s, i) in item.source_names" :key="i">
              <span class="idx">{{ i + 1 }}</span>
              <span class="name">{{ s }}</span>
              <a :href="item.url" target="_blank" rel="noopener">{{ item.url }}</a>
            </div>
          </div>
        </div>
      </div>

      <div class="detail-side">
        <div class="side-stack">
          <ConceptPanel :terms="item.terms" ref="conceptPanel" />
          <AskAgent :item="item" />
        </div>
      </div>
    </div>
  </div>
  <div class="page" v-else>
    <div class="empty-state"><div class="big">⏳</div>加载中…</div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { api } from '../api'
import ConceptPanel from '../components/ConceptPanel.vue'
import AskAgent from '../components/AskAgent.vue'

const route = useRoute()
const item = ref(null)
const conceptPanel = ref(null)

// 自定义渲染：把术语词高亮为可点击（点击后滚动到侧边概念卡片）
const renderer = new marked.Renderer()
renderer.strong = ({ tokens }) => {
  const text = tokens.map(t => t.raw).join('')
  return `<strong data-term="${escapeHtml(text)}">${escapeHtml(text)}</strong>`
}
marked.setOptions({ renderer, breaks: true, gfm: true })

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]))
}

const renderedBody = computed(() => {
  if (!item.value?.content) return ''
  return DOMPurify.sanitize(marked.parse(item.value.content), {
    ADD_ATTR: ['target'],
  })
})

function fmtTime(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}

onMounted(async () => {
  item.value = await api.item(route.params.id)
  emitLoaded()
  // 点击正文中的加粗术语 → 侧边栏定位
  document.querySelector('.article-body')?.addEventListener('click', (e) => {
    const strong = e.target.closest('strong[data-term]')
    if (strong && conceptPanel.value) {
      conceptPanel.value.focusTerm(strong.dataset.term)
    }
  })
})

const emit = defineEmits(['loaded'])
function emitLoaded() { emit('loaded') }
</script>
