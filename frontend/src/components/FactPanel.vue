<script setup>
import { computed } from 'vue'

const props = defineProps({
  source: { type: String, default: '' },
  facts: { type: Array, default: () => [] },
  validation: { type: Object, default: null }
})

const segments = computed(() => {
  if (!props.source) return []
  const ordered = [...props.facts].sort((a, b) => a.start - b.start)
  const output = []
  let cursor = 0
  for (const fact of ordered) {
    if (fact.start > cursor) {
      output.push({ text: props.source.slice(cursor, fact.start), fact: null })
    }
    output.push({ text: props.source.slice(fact.start, fact.end), fact })
    cursor = fact.end
  }
  if (cursor < props.source.length) {
    output.push({ text: props.source.slice(cursor), fact: null })
  }
  return output
})
</script>

<template>
  <section class="fact-panel">
    <header>
      <div>
        <p class="section-label">FACT LOCK</p>
        <h3>事实锁定与风险报告</h3>
      </div>
      <el-tag v-if="validation" :type="validation.publishable ? 'success' : 'danger'" round>
        {{ validation.publishable ? '自动校验通过' : '存在可疑事实' }}
      </el-tag>
    </header>

    <div v-if="segments.length" class="source-highlight">
      <template v-for="(segment, index) in segments" :key="index">
        <mark v-if="segment.fact" :title="segment.fact.label">{{ segment.text }}</mark>
        <span v-else>{{ segment.text }}</span>
      </template>
    </div>
    <el-empty v-else description="生成后将在这里高亮原文事实" :image-size="70" />

    <div v-if="facts.length" class="fact-chips">
      <el-tag v-for="fact in facts" :key="fact.id" effect="plain" round>
        {{ fact.label }} · {{ fact.value }}
      </el-tag>
    </div>

    <el-alert
      v-if="validation && !validation.publishable"
      title="发现原文外或绑定关系不一致的事实"
      type="error"
      :closable="false"
      show-icon
    >
      <ul class="risk-list">
        <li v-for="(risk, index) in validation.suspicious_facts" :key="index">
          <strong>{{ risk.value }}</strong>：{{ risk.reason }}（{{ risk.platform }}）
        </li>
      </ul>
    </el-alert>
  </section>
</template>

