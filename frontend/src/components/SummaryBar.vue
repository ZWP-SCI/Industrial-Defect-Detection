<template>
  <div class="summary-bar panel-card">
    <GlowBadge :label="detail.predLabel" />
    <span class="summary-name" :title="detail.imageName">{{ detail.imageName }}</span>
    <span class="summary-item">异常分数 <b class="num">{{ detail.predScore.toFixed(4) }}</b></span>
    <span class="summary-item">判定阈值 <b class="num">{{ detail.threshold.toFixed(4) }}</b></span>
    <span class="summary-item">耗时 <b class="num">{{ (detail.inferenceTime / 1000).toFixed(1) }} 秒</b></span>
    <span class="summary-item">检测时间 <b class="num">{{ formatTime(detail.detectedAt) }}</b></span>
  </div>
</template>

<script setup lang="ts">
import type { RecordDetailResponse } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'

defineProps<{ detail: RecordDetailResponse }>()

function formatTime(value: string) {
  return value.replace('T', ' ')
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.summary-bar {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 14px 18px;
  flex-wrap: wrap;
}

.summary-name {
  color: $text-primary;
  font-weight: 600;
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.summary-item {
  color: $text-secondary;
  font-size: 13px;

  b {
    color: $text-primary;
    margin-left: 4px;
  }
}
</style>