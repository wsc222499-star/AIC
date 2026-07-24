<script setup>
import { computed, ref } from 'vue'
import { Check, CopyDocument, Download, Warning } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  outputs: { type: Object, default: () => ({}) },
  result: { type: Object, default: null },
  streaming: Boolean,
  activePlatform: { type: String, default: 'xiaohongshu' }
})

const emit = defineEmits(['update:activePlatform', 'feedback'])
const localTab = computed({
  get: () => props.activePlatform,
  set: (value) => emit('update:activePlatform', value)
})

const platformMeta = {
  xiaohongshu: { label: '小红书', icon: '红', subtitle: '种草标题 · 正文 · 标签' },
  video: { label: '短视频', icon: '映', subtitle: '开场 · 口播 · 分镜' },
  moments: { label: '朋友圈', icon: '友', subtitle: '短文案 · 金句 · 九宫格' }
}

const availablePlatforms = computed(() =>
  Object.keys(platformMeta).filter((key) => key in props.outputs)
)

const currentText = computed(() => props.outputs[localTab.value] || '')

async function copyCurrent() {
  if (!currentText.value) return
  await navigator.clipboard.writeText(currentText.value)
  ElMessage.success('内容已复制')
}

function downloadAll() {
  if (!props.result) return
  const sections = availablePlatforms.value.map(
    (key) => `## ${platformMeta[key].label}\n\n${props.outputs[key]}`
  )
  const report = props.result.validation
  const content = [
    '# 文旅内容 AI 转换结果',
    '',
    `- 生成时间：${new Date(props.result.created_at).toLocaleString('zh-CN')}`,
    `- 模型：${props.result.provider} / ${props.result.model}`,
    `- 事实准确率：${report.accuracy}%`,
    `- 自动发布状态：${report.publishable ? '通过，仍需人工审批' : '阻止发布'}`,
    '',
    ...sections,
    '',
    '> 自动校验不能替代景区责任人审核；动态信息请以发布当天官方公告为准。'
  ].join('\n')
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `文旅内容-${Date.now()}.md`
  link.click()
  URL.revokeObjectURL(link.href)
}
</script>

<template>
  <section class="result-panel">
    <header class="result-header">
      <div>
        <p class="section-label">CONTENT STUDIO</p>
        <h2>三平台内容工作台</h2>
        <p>实时接收服务端 SSE 内容，完成后自动执行事实校验。</p>
      </div>
      <div class="result-actions">
        <el-button :icon="CopyDocument" :disabled="!currentText" @click="copyCurrent">复制当前</el-button>
        <el-button :icon="Download" type="primary" :disabled="!result" @click="downloadAll">
          导出全部
        </el-button>
      </div>
    </header>

    <div v-if="result" class="quality-bar" :class="{ blocked: !result.validation.publishable }">
      <span class="quality-icon">
        <el-icon><Check v-if="result.validation.publishable" /><Warning v-else /></el-icon>
      </span>
      <div>
        <small>自动事实检查</small>
        <strong>{{ result.validation.publishable ? '通过，可进入人工复核' : '未通过，已阻止发布' }}</strong>
      </div>
      <dl>
        <div><dt>准确率</dt><dd>{{ result.validation.accuracy }}%</dd></div>
        <div><dt>耗时</dt><dd>{{ result.duration_ms }}ms</dd></div>
        <div><dt>引擎</dt><dd>{{ result.provider }}</dd></div>
      </dl>
    </div>

    <el-tabs v-if="availablePlatforms.length" v-model="localTab" class="platform-tabs">
      <el-tab-pane v-for="key in availablePlatforms" :key="key" :name="key">
        <template #label>
          <span class="tab-label">
            <i>{{ platformMeta[key].icon }}</i>
            <span><strong>{{ platformMeta[key].label }}</strong><small>{{ platformMeta[key].subtitle }}</small></span>
          </span>
        </template>
        <article class="output-paper">
          <div class="paper-topline">
            <span>{{ platformMeta[key].label }} CONTENT</span>
            <el-tag v-if="streaming" type="warning" effect="plain" round>流式生成中</el-tag>
          </div>
          <pre>{{ outputs[key] || '等待内容流入…' }}<span v-if="streaming" class="typing-cursor"></span></pre>
        </article>
      </el-tab-pane>
    </el-tabs>

    <el-empty v-else description="输入讲解词后，一键生成平台内容" :image-size="110" />

    <footer v-if="result" class="result-footer">
      <p>对结果有帮助？提交反馈会写入本地 SQLite，用于后续 Prompt 优化。</p>
      <el-button text type="primary" @click="emit('feedback', localTab)">评价当前结果</el-button>
    </footer>
  </section>
</template>

