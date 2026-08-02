<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Clock, MagicStick, Menu, Picture, Promotion, Reading, VideoPlay } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import FactPanel from './components/FactPanel.vue'
import HistoryDrawer from './components/HistoryDrawer.vue'
import ImageGenerator from './components/ImageGenerator.vue'
import ResultPanel from './components/ResultPanel.vue'
import { getHealth, getHistory, streamConvert, submitFeedback } from './api/client'

const sourceText = ref('')
const form = reactive({
  platform: 'all',
  audience: '年轻游客',
  goal: '收藏种草',
  tone: '自然松弛',
  video_duration: '15s'
})
const privacyConfirmed = ref(false)
const generating = ref(false)
const progressText = ref('')
const outputs = reactive({})
const result = ref(null)
const activePlatform = ref('xiaohongshu')
const historyVisible = ref(false)
const historyLoading = ref(false)
const historyItems = ref([])
const health = ref({ status: 'loading', provider: 'demo', model: null, ai_enabled: false })
const feedbackVisible = ref(false)
const feedback = reactive({ platform: 'xiaohongshu', rating: 5, comment: '' })
const abortController = ref(null)

const examples = [
  {
    label: '合成示例 · 清源古镇',
    text: '清源古镇始建于明洪武二十年（1387年），位于云州市青溪县。镇内听雨桥由工匠周启明主持修建，现存古桥七座。旺季参考票价为80元，实际价格请以景区当天公告为准。'
  },
  {
    label: '合成示例 · 星河湿地公园',
    text: '星河湿地公园位于临川市北湖区，于2016年正式开放。公园规划面积2.6平方公里，核心景观观鸟塔高约28米。园内每周一闭馆维护，免费开放信息请以当天公告为准。'
  }
]

const charCount = computed(() => sourceText.value.length)
const canGenerate = computed(
  () => sourceText.value.trim().length >= 30 && privacyConfirmed.value && !generating.value
)

function clearResult() {
  Object.keys(outputs).forEach((key) => delete outputs[key])
  result.value = null
  progressText.value = ''
}

function loadExample(example) {
  sourceText.value = example.text
  privacyConfirmed.value = true
  clearResult()
  ElMessage.success('已载入合成示例')
}

function appendEmoji(emoji) {
  sourceText.value += emoji
}

async function generate() {
  if (sourceText.value.trim().length < 30) {
    ElMessage.warning('请先输入至少 30 个字符的官方讲解词')
    return
  }
  if (!privacyConfirmed.value) {
    ElMessage.warning('请确认原文已完成脱敏')
    return
  }

  abortController.value?.abort()
  abortController.value = new AbortController()
  clearResult()
  generating.value = true
  const requested = form.platform === 'all'
    ? ['xiaohongshu', 'video', 'moments']
    : [form.platform]
  requested.forEach((key) => {
    outputs[key] = ''
  })
  activePlatform.value = requested[0]

  try {
    await streamConvert(
      {
        source_text: sourceText.value,
        ...form
      },
      ({ event, data }) => {
        if (event === 'progress') progressText.value = data.message
        if (event === 'platform') activePlatform.value = data.platform
        if (event === 'chunk') outputs[data.platform] = (outputs[data.platform] || '') + data.content
        if (event === 'complete') {
          result.value = data
          Object.assign(outputs, data.outputs)
          progressText.value = '生成与事实校验完成'
        }
        if (event === 'error') throw new Error(data.message)
      },
      abortController.value.signal
    )
    ElMessage.success('平台内容与事实报告已生成')
    await refreshHistory()
  } catch (error) {
    if (error.name !== 'AbortError') {
      clearResult()
      ElMessage.error(error.message || '生成失败')
    }
  } finally {
    generating.value = false
  }
}

async function refreshHistory() {
  historyLoading.value = true
  try {
    const data = await getHistory({ page: 1, page_size: 30 })
    historyItems.value = data.items
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    historyLoading.value = false
  }
}

function selectHistory(item) {
  sourceText.value = item.source_text
  result.value = item
  Object.keys(outputs).forEach((key) => delete outputs[key])
  Object.assign(outputs, item.outputs)
  activePlatform.value = Object.keys(item.outputs)[0] || 'xiaohongshu'
  privacyConfirmed.value = true
  historyVisible.value = false
}

function openFeedback(platform) {
  feedback.platform = platform
  feedback.rating = 5
  feedback.comment = ''
  feedbackVisible.value = true
}

async function sendFeedback() {
  try {
    await submitFeedback({
      conversion_id: result.value.id,
      platform: feedback.platform,
      rating: feedback.rating,
      comment: feedback.comment
    })
    feedbackVisible.value = false
    ElMessage.success('感谢反馈')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(async () => {
  try {
    health.value = await getHealth()
  } catch {
    health.value = { status: 'error', provider: 'offline', model: null, ai_enabled: false }
  }
  await refreshHistory()
})

onBeforeUnmount(() => abortController.value?.abort())
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="#" aria-label="旅语 AI 首页">
        <span class="brand-mark"><MagicStick /></span>
        <span><strong>旅语 AI</strong><small>文旅内容转换平台</small></span>
      </a>
      <div class="top-actions">
        <span class="engine-pill" :class="{ online: health.ai_enabled }">
          <i></i>
          {{ health.ai_enabled ? `${health.provider} · ${health.model}` : '离线演示引擎' }}
        </span>
        <el-button :icon="Clock" round @click="historyVisible = true">历史记录</el-button>
      </div>
    </header>

    <main>
      <section class="hero">
        <div>
          <p class="hero-kicker">TOURISM CONTENT COPILOT</p>
          <h1>让官方讲解词，<br /><em>长成平台原生内容。</em></h1>
          <p>锁定事实底稿，一键适配小红书、短视频和朋友圈；内容更会传播，事实不被改写。</p>
        </div>
        <dl>
          <div><dt>4</dt><dd>内容与图片</dd></div>
          <div><dt>SSE</dt><dd>流式输出</dd></div>
          <div><dt>≥99%</dt><dd>事实目标</dd></div>
        </dl>
      </section>

      <section class="studio-grid">
        <article class="control-card">
          <header class="card-heading">
            <div>
              <p class="section-label">01 · SOURCE</p>
              <h2>输入官方讲解词</h2>
              <p>请使用经过审核、完成脱敏的最新材料。</p>
            </div>
            <el-button text @click="sourceText = ''; clearResult()">清空</el-button>
          </header>

          <div class="example-row">
            <span>快速载入：</span>
            <el-button v-for="example in examples" :key="example.label" size="small" round @click="loadExample(example)">
              {{ example.label }}
            </el-button>
          </div>

          <el-input
            v-model="sourceText"
            type="textarea"
            :rows="12"
            maxlength="12000"
            resize="vertical"
            placeholder="粘贴至少 30 字的景区官方讲解词。请勿包含游客姓名、手机号、住址、画像或行为轨迹。"
            @input="clearResult"
          />
          <div class="input-meta">
            <span>字符数 {{ charCount.toLocaleString('zh-CN') }} / 12,000</span>
            <div class="emoji-row">
              <button v-for="emoji in ['✨', '🌿', '📍', '📷', '💡']" :key="emoji" type="button" @click="appendEmoji(emoji)">
                {{ emoji }}
              </button>
            </div>
          </div>

          <el-checkbox v-model="privacyConfirmed" class="privacy-check">
            我已确认原文完成脱敏，不含游客个人身份信息、画像或行为轨迹
          </el-checkbox>

          <el-divider />

          <div class="settings-grid">
            <label>
              <span>生成范围</span>
              <el-select v-model="form.platform">
                <el-option label="一次生成三个平台" value="all" />
                <el-option label="仅小红书" value="xiaohongshu" />
                <el-option label="仅短视频" value="video" />
                <el-option label="仅朋友圈" value="moments" />
              </el-select>
            </label>
            <label>
              <span>目标受众</span>
              <el-select v-model="form.audience">
                <el-option v-for="item in ['年轻游客', '亲子家庭', '文化爱好者', '大众游客']" :key="item" :label="item" :value="item" />
              </el-select>
            </label>
            <label>
              <span>传播目标</span>
              <el-select v-model="form.goal">
                <el-option v-for="item in ['收藏种草', '到访转化', '文化传播', '活动预热']" :key="item" :label="item" :value="item" />
              </el-select>
            </label>
            <label>
              <span>表达语气</span>
              <el-select v-model="form.tone">
                <el-option v-for="item in ['自然松弛', '热情有梗', '文化质感', '亲切克制']" :key="item" :label="item" :value="item" />
              </el-select>
            </label>
          </div>

          <div v-if="form.platform === 'all' || form.platform === 'video'" class="duration-switch">
            <span>视频版本</span>
            <el-radio-group v-model="form.video_duration">
              <el-radio-button value="15s">15 秒</el-radio-button>
              <el-radio-button value="60s">60 秒</el-radio-button>
            </el-radio-group>
          </div>

          <el-button
            class="generate-button"
            type="primary"
            size="large"
            :icon="Promotion"
            :loading="generating"
            :disabled="!canGenerate"
            @click="generate"
          >
            {{ generating ? progressText || '正在生成…' : '一键生成平台内容' }}
          </el-button>
        </article>

        <aside class="workflow-card">
          <p class="section-label">WORKFLOW</p>
          <h3>内容生成安全链路</h3>
          <ol>
            <li><span><Reading /></span><div><strong>事实提取</strong><small>锁定地点、年份、人物与数值</small></div></li>
            <li><span><MagicStick /></span><div><strong>平台改写</strong><small>三套 Prompt 独立控制调性</small></div></li>
            <li><span><VideoPlay /></span><div><strong>流式呈现</strong><small>SSE 推送生成状态和内容</small></div></li>
            <li><span><Menu /></span><div><strong>独立校验</strong><small>阻止新增事实和主体改绑</small></div></li>
            <li><span><Picture /></span><div><strong>视觉生成</strong><small>独立模型生成宣传图片</small></div></li>
          </ol>
          <div class="guardrail-note">
            <strong>事实红线</strong>
            <p>自动通过只代表未发现原文外硬事实，最终发布仍需景区责任人审批。</p>
          </div>
        </aside>
      </section>

      <FactPanel
        :source="sourceText"
        :facts="result?.facts || []"
        :validation="result?.validation || null"
      />

      <ResultPanel
        v-model:active-platform="activePlatform"
        :outputs="outputs"
        :result="result"
        :streaming="generating"
        @feedback="openFeedback"
      />

      <ImageGenerator :source="sourceText" />
    </main>

    <footer class="site-footer">
      <span>旅语 AI · 让权威内容更会传播</span>
      <span>FastAPI · Vue 3 · SQLite · SSE</span>
    </footer>

    <HistoryDrawer
      v-model="historyVisible"
      :items="historyItems"
      :loading="historyLoading"
      @refresh="refreshHistory"
      @select="selectHistory"
    />

    <el-dialog v-model="feedbackVisible" title="评价当前结果" width="min(460px, 92vw)">
      <el-form label-position="top">
        <el-form-item label="满意度">
          <el-rate v-model="feedback.rating" show-text />
        </el-form-item>
        <el-form-item label="改进建议">
          <el-input v-model="feedback.comment" type="textarea" :rows="4" maxlength="1000" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="feedbackVisible = false">取消</el-button>
        <el-button type="primary" @click="sendFeedback">提交反馈</el-button>
      </template>
    </el-dialog>
  </div>
</template>
