<template>
  <div class="page">
    <div class="list-head">
      <h1 class="list-title">AI 前沿资讯</h1>
      <p class="list-sub">自动采集 · 去重整合 · AI 解读，为产品经理打造的 AI 情报站</p>
    </div>

    <div class="update-bar" v-if="meta">
      <div class="item">📚 共 <b>{{ meta.total_items }}</b> 条资讯</div>
      <div class="divider"></div>
      <div class="item">🏷 分类 <b>{{ meta.categories?.length || 0 }}</b> 类</div>
      <div class="divider"></div>
      <div class="item">🕒 每 {{ freqHours }} 小时自动更新</div>
      <div class="item" style="margin-left:auto" v-if="isMock">⚡ 模拟模式 · 未配置 API Key</div>
      <button class="chip" style="margin-left:auto" v-else @click="refresh">🔄 立即更新</button>
    </div>

    <div class="filter-bar">
      <div class="search-box">
        <span>🔍</span>
        <input v-model="keyword" placeholder="搜索标题 / 摘要…" @input="onSearch" />
      </div>
      <div class="chip-group">
        <button class="chip" :class="{ active: category === '' }" @click="setCategory('')">全部</button>
        <button v-for="c in categories" :key="c" class="chip"
                :class="{ active: category === c }" @click="setCategory(c)">{{ c }}</button>
      </div>
    </div>

    <div class="card-list">
      <router-link v-for="it in items" :key="it.id" class="item-card" :to="`/item/${it.id}`">
        <div class="card-top">
          <span class="cat-tag">{{ it.category }}</span>
          <span v-if="it.is_multi_source" class="multi-badge" :title="it.source_names.join('、')">
            多源整合 ×{{ it.source_ids.length }}
          </span>
        </div>
        <div class="card-title">{{ it.title }}</div>
        <div class="card-summary" v-if="it.summary">{{ it.summary }}</div>
        <div class="card-foot">
          <span>🕒 {{ fmtTime(it.published_at) }}</span>
          <span class="src">
            <span v-for="(s, i) in it.source_names" :key="i" style="display:inline-flex;align-items:center;gap:4px">
              <span class="src-dot"></span>{{ s }}
            </span>
          </span>
        </div>
      </router-link>
    </div>

    <div v-if="loading" class="loading-more">加载中…</div>
    <div v-else-if="!items.length" class="empty-state">
      <div class="big">🛰️</div>
      <div>暂无资讯。首次运行会自动采集，也可以点击"立即更新"。</div>
    </div>
    <div v-else-if="!hasMore" class="loading-more">— 已经到底啦 —</div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'

const items = ref([])
const page = ref(1)
const total = ref(0)
const loading = ref(false)
const keyword = ref('')
const category = ref('')
const meta = ref(null)
const freqHours = computed(() => meta.value?.site ? 12 : 12)

let searchTimer = null

const categories = computed(() => meta.value?.categories || [])
const hasMore = computed(() => items.value.length < total.value)
const isMock = computed(() => meta.value?.llm_mode === 'mock')

function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const diff = Date.now() - d.getTime()
  if (diff < 3600e3) return `${Math.max(1, Math.floor(diff / 60e3))} 分钟前`
  if (diff < 86400e3) return `${Math.floor(diff / 3600e3)} 小时前`
  return d.toLocaleString('zh-CN', { month: 'numeric', day: 'numeric' })
}

async function load(reset = false) {
  if (loading.value) return
  if (reset) { page.value = 1; items.value = [] }
  loading.value = true
  try {
    const data = await api.items({
      page: page.value, page_size: 20,
      q: keyword.value.trim(), category: category.value,
    })
    total.value = data.total
    items.value = reset ? data.items : [...items.value, ...data.items]
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
    emitLoaded()
  }
}

const emit = defineEmits(['loaded'])
function emitLoaded() { emit('loaded') }

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => load(true), 350)
}
function setCategory(c) {
  category.value = c
  load(true)
}
async function refresh() {
  await api.collect()
  await load(true)
  emitLoaded()
}

function onScroll() {
  const nearBottom = window.innerHeight + window.scrollY >= document.body.scrollHeight - 300
  if (nearBottom && !loading.value && hasMore.value) {
    page.value += 1
    load()
  }
}

onMounted(() => {
  load(true)
  window.addEventListener('scroll', onScroll, { passive: true })
  emitLoaded()
})
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll))
</script>
