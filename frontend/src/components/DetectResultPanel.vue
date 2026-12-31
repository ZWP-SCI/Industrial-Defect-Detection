<template>
  <div class="result-panel">
    <div class="result-head">
      <GlowBadge :label="result.predLabel" />
      <span class="result-title">{{ result.predLabel === '异常' ? '检测到产品缺陷' : '未检测到缺陷' }}</span>
      <span v-if="result.experimental" class="experimental-tag">实验模型</span>
    </div>

    <div class="result-grid">
      <div class="result-item">
        <span class="item-label">产品类别</span>
        <span class="item-value">{{ result.category }}</span>
      </div>
      <div class="result-item">
        <span class="item-label">异常分数</span>
        <span class="item-value num score">{{ result.predScore.toFixed(4) }}</span>
      </div>
      <div class="result-item">
        <span class="item-label">判定阈值</span>
        <span class="item-value num">{{ result.threshold.toFixed(4) }}</span>
      </div>
      <div class="result-item">
        <span class="item-label">检测耗时</span>
        <span class="item-value num">{{ (result.inferenceTime / 1000).toFixed(1) }} 秒</span>
      </div>
      <div class="result-item">
        <span class="item-label">检测时间</span>
        <span class="item-value num">{{ formatTime(result.detectedAt) }}</span>
      </div>
      <div class="result-item">
        <span class="item-label">检测模式</span>
        <span class="item-value">{{ result.experimental ? '实验检测' : '正式检测' }}</span>
      </div>
      <div v-if="result.modelVersion" class="result-item">
        <span class="item-label">模型版本</span>
        <span class="item-value num">{{ result.modelVersion }}</span>
      </div>
    </div>

    <div class="result-image">
      <img :src="result.artifacts.maskOverlay" alt="缺陷叠加图" />
    </div>

    <el-button type="primary" class="goto-btn" @click="$emit('go-visualization')">
      查看缺陷可视化分析
    </el-button>
  </div>
</template>

<script setup lang="ts">
import type { DetectionResultResponse } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'

defineProps<{ result: DetectionResultResponse }>()

defineEmits<{ (e: 'go-visualization'): void }>()

function formatTime(value: string) {
  return value.replace('T', ' ')
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.result-panel {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.result-head {
  display: flex;
  align-items: center;
  gap: 12px;
}

.result-title {
  color: $text-primary;
  font-size: 15px;
  font-weight: 600;
}

.experimental-tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 3px;
  color: #e6a23c;
  border: 1px solid rgba(230, 162, 60, 0.5);
  background: rgba(230, 162, 60, 0.12);
}

.result-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.result-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 14px;
  background: rgba(30, 35, 48, 0.7);
  border: 1px solid $border-panel;
  border-radius: 6px;
}

.item-label {
  color: $text-secondary;
  font-size: 12px;
}

.item-value {
  color: $text-primary;
  font-size: 16px;
  font-weight: 600;

  &.score {
    font-size: 20px;
    color: $accent;
  }
}

.result-image {
  border-radius: 6px;
  overflow: hidden;
  background: #10121a;
  border: 1px solid $border-panel;

  img {
    display: block;
    width: 100%;
    max-height: 220px;
    object-fit: contain;
  }
}

.goto-btn {
  align-self: flex-start;
}
</style>