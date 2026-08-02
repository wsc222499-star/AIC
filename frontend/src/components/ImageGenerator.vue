<script setup>
import { computed, reactive, ref } from 'vue'
import { Download, MagicStick, Picture } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { generateImage } from '../api/client'

const props = defineProps({
  source: { type: String, default: '' }
})

const prompt = ref('')
const generating = ref(false)
const result = ref(null)
const options = reactive({
  size: '1024x1536',
  quality: 'medium'
})

const canGenerate = computed(() => prompt.value.trim().length >= 10 && !generating.value)
const downloadName = computed(() => `旅语AI-${result.value?.size || 'image'}.png`)

function useSource() {
  const source = props.source.trim()
  if (!source) {
    ElMessage.warning('请先输入官方讲解词')
    return
  }
  prompt.value = [
    '创作文旅宣传摄影作品，画面自然真实、构图有层次、光线温暖，不添加文字、水印或品牌标识。',
    `内容依据：${source.slice(0, 700)}`,
    '只呈现原文明确提到的景观元素，不虚构人物、荣誉、价格或历史细节。'
  ].join('\n')
  result.value = null
  ElMessage.success('已根据讲解词生成图片提示词')
}

async function submit() {
  if (!canGenerate.value) {
    ElMessage.warning('请输入至少 10 个字符的图片提示词')
    return
  }
  generating.value = true
  result.value = null
  try {
    result.value = await generateImage({
      prompt: prompt.value,
      ...options
    })
    ElMessage.success(result.value.provider === 'demo' ? '演示预览已生成' : '宣传图片已生成')
  } catch (error) {
    ElMessage.error(error.message || '图片生成失败')
  } finally {
    generating.value = false
  }
}
</script>

<template>
  <section class="image-generator">
    <header class="image-generator__header">
      <div>
        <p class="section-label">04 · VISUAL</p>
        <h2>生成文旅宣传图片</h2>
        <p>把讲解词转成视觉提示词，生成适配社交平台的宣传素材。</p>
      </div>
      <span class="image-badge"><Picture /> GPT Image</span>
    </header>

    <div class="image-generator__grid">
      <div class="image-controls">
        <div class="image-prompt-heading">
          <strong>图片提示词</strong>
          <el-button text :icon="MagicStick" @click="useSource">引用讲解词</el-button>
        </div>
        <el-input
          v-model="prompt"
          type="textarea"
          :rows="8"
          maxlength="2000"
          show-word-limit
          resize="vertical"
          placeholder="例如：清晨薄雾中的江南古镇，石桥与河面倒影，纪实旅行摄影，柔和自然光，不添加文字……"
          @input="result = null"
        />

        <div class="image-options">
          <label>
            <span>画幅</span>
            <el-select v-model="options.size">
              <el-option label="竖版 · 1024×1536" value="1024x1536" />
              <el-option label="方形 · 1024×1024" value="1024x1024" />
              <el-option label="横版 · 1536×1024" value="1536x1024" />
            </el-select>
          </label>
          <label>
            <span>质量</span>
            <el-select v-model="options.quality">
              <el-option label="草稿 · Low" value="low" />
              <el-option label="标准 · Medium" value="medium" />
              <el-option label="精细 · High" value="high" />
            </el-select>
          </label>
        </div>

        <el-button
          class="image-generate-button"
          type="primary"
          size="large"
          :icon="Picture"
          :loading="generating"
          :disabled="!canGenerate"
          @click="submit"
        >
          {{ generating ? '图片生成中，最长约需 2 分钟…' : '生成宣传图片' }}
        </el-button>
        <p class="image-safety-note">图片会经过模型安全检查；发布前仍需进行事实、肖像与版权审核。</p>
      </div>

      <div class="image-preview" :class="{ ready: result }">
        <template v-if="result">
          <img :src="result.image_url" :alt="result.prompt" />
          <div class="image-preview__meta">
            <span>{{ result.provider }} · {{ result.model }}</span>
            <span>{{ result.size }} · {{ result.quality }}</span>
          </div>
          <el-button
            tag="a"
            :href="result.image_url"
            :download="downloadName"
            :icon="Download"
            round
          >
            下载图片
          </el-button>
        </template>
        <template v-else>
          <span><Picture /></span>
          <strong>{{ generating ? '正在绘制画面' : '图片预览区' }}</strong>
          <small>{{ generating ? '请保持页面开启' : '设置提示词后生成首张宣传图' }}</small>
        </template>
      </div>
    </div>
  </section>
</template>
