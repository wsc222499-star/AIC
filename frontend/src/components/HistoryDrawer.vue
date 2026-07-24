<script setup>
import { Calendar, Document, Refresh } from '@element-plus/icons-vue'

defineProps({
  modelValue: Boolean,
  items: { type: Array, default: () => [] },
  loading: Boolean
})

const emit = defineEmits(['update:modelValue', 'select', 'refresh'])

const platformName = (value) =>
  ({ all: '三平台', xiaohongshu: '小红书', video: '短视频', moments: '朋友圈' })[value] ||
  value

const formatTime = (value) =>
  new Intl.DateTimeFormat('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  }).format(new Date(value))
</script>

<template>
  <el-drawer
    :model-value="modelValue"
    title="最近生成记录"
    size="min(420px, 92vw)"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div class="drawer-title">
        <div>
          <small>HISTORY</small>
          <strong>最近生成记录</strong>
        </div>
        <el-button :icon="Refresh" circle :loading="loading" @click="emit('refresh')" />
      </div>
    </template>

    <el-skeleton v-if="loading" :rows="5" animated />
    <el-empty v-else-if="!items.length" description="还没有历史记录" />
    <div v-else class="history-list">
      <button
        v-for="item in items"
        :key="item.id"
        class="history-item"
        type="button"
        @click="emit('select', item)"
      >
        <span class="history-icon"><el-icon><Document /></el-icon></span>
        <span class="history-content">
          <strong>{{ item.source_text.slice(0, 38) }}{{ item.source_text.length > 38 ? '…' : '' }}</strong>
          <small>
            <el-icon><Calendar /></el-icon>
            {{ formatTime(item.created_at) }} · {{ platformName(item.platform) }}
          </small>
        </span>
        <span class="history-score" :class="{ danger: !item.validation.publishable }">
          {{ item.validation.accuracy }}%
        </span>
      </button>
    </div>
  </el-drawer>
</template>

