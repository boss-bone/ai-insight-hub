<template>
  <div class="panel">
    <div class="panel-title">📖 概念解释
      <span style="font-size:12px;font-weight:400;color:var(--text-3)">为 PM 准备的白话版</span>
    </div>
    <div v-if="terms.length">
      <div v-for="(t, i) in terms" :key="i" class="term-card"
           :ref="el => setRef(i, el)" :class="{ flash: flashIndex === i }">
        <div class="term-name">
          {{ t.term }}
          <span v-if="t.abbreviation" class="abb">{{ t.abbreviation }}</span>
          <span class="diff" :class="t.difficulty || 'medium'">
            {{ diffText(t.difficulty) }}
          </span>
        </div>
        <div class="term-explain">{{ t.explanation }}</div>
        <div v-if="t.analogy" class="term-analogy">{{ t.analogy }}</div>
      </div>
    </div>
    <div v-else style="padding:16px;color:var(--text-3);font-size:13px">
      暂无概念标注（配置 API Key 后由 AI 自动识别）
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({ terms: { type: Array, default: () => [] } })
const cardRefs = ref([])
const flashIndex = ref(-1)

function setRef(i, el) {
  if (el) cardRefs.value[i] = el
}

function diffText(d) {
  return { easy: '易懂', medium: '进阶', hard: '硬核' }[d] || '进阶'
}

function focusTerm(term) {
  const idx = props.terms.findIndex(t =>
    term.includes(t.abbreviation) || t.abbreviation?.includes(term) ||
    t.term.includes(term)
  )
  if (idx < 0 || !cardRefs.value[idx]) return
  flashIndex.value = idx
  cardRefs.value[idx].scrollIntoView({ behavior: 'smooth', block: 'center' })
  setTimeout(() => { flashIndex.value = -1 }, 1800)
}

defineExpose({ focusTerm })
</script>
