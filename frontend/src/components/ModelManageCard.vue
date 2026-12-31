<template>
  <div class="model-manage-card panel-card">
    <div class="glow-line top-line"></div>

    <div class="card-head">
      <span class="category-name">{{ entry.name }}</span>
      <span v-if="entry.available" class="available-badge">可用</span>
      <span v-else class="status-badge" :class="badgeClass">{{ entry.statusText }}</span>
    </div>

    <template v-if="entry.available">
      <div class="info-list">
        <div class="info-row">
          <span class="info-label">模型类型</span>
          <span class="info-value">PatchCore</span>
        </div>
        <div class="info-row" v-if="entry.modelVersion">
          <span class="info-label">模型版本</span>
          <span class="info-value num">{{ entry.modelVersion }}</span>
        </div>
        <div class="info-row" v-if="entry.imageSize">
          <span class="info-label">图像分辨率</span>
          <span class="info-value num">{{ entry.imageSize }} × {{ entry.imageSize }}</span>
        </div>
        <div class="info-row" v-if="entry.confirmedAt">
          <span class="info-label">确认时间</span>
          <span class="info-value num">{{ entry.confirmedAt?.replace('T', ' ') }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">检查点路径</span>
          <span class="info-value path num" :title="entry.checkpointPath ?? ''">
            {{ entry.checkpointPath }}
          </span>
        </div>
        <div class="info-row" v-if="threshold !== null">
          <span class="info-label">生效阈值</span>
          <span class="info-value num">{{ threshold.toFixed(4) }}（{{ thresholdSource }}）</span>
        </div>
      </div>

      <ThresholdEditor
        v-if="threshold !== null && thresholdSource"
        :category="entry.name"
        :threshold="threshold"
        :threshold-source="thresholdSource"
        :saving="saving"
        @save="handleSave"
      />

      <el-button
        link
        type="primary"
        class="metrics-link"
        @click="$router.push({ path: '/performance', query: { category: entry.name } })"
      >
        查看性能指标
      </el-button>
    </template>

    <template v-else-if="entry.experimental && entry.experimentalReady">
      <div class="experimental-box">
        <div class="info-list">
          <div class="info-row">
            <span class="info-label">模型算法</span>
            <span class="info-value">PatchCore（实验模型）</span>
          </div>
          <div class="info-row">
            <span class="info-label">模型状态</span>
            <span class="info-value">{{ entry.statusText }}，待人工确认</span>
          </div>
          <div class="info-row">
            <span class="info-label">模型版本</span>
            <span class="info-value num">{{ entry.modelVersion }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">图像分辨率</span>
            <span class="info-value num">{{ entry.imageSize }} × {{ entry.imageSize }}</span>
          </div>
          <div class="info-row" v-if="entry.threshold !== null">
            <span class="info-label">校准阈值</span>
            <span class="info-value num">
              {{ entry.threshold.toFixed(4) }}（{{ entry.thresholdSource }}）
            </span>
          </div>
          <div class="info-row">
            <span class="info-label">检查点路径</span>
            <span class="info-value path num" :title="entry.checkpointPath ?? ''">
              {{ entry.checkpointPath }}
            </span>
          </div>
        </div>

        <p v-if="entry.experimentDescription" class="experiment-desc">
          {{ entry.experimentDescription }}
        </p>

        <el-button
          link
          type="primary"
          class="metrics-link"
          @click="$router.push({ path: '/performance', query: { category: entry.name } })"
        >
          查看实验性能指标
        </el-button>
      </div>
    </template>

    <template v-else>
      <div class="unavailable-box">
        <p class="unavailable-text">该类别需先完成训练与校准，暂无可用模型</p>
        <p v-if="entry.failureReason" class="failure-text">
          失败原因：{{ entry.failureReason }}
        </p>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ModelRegistryEntryResponse } from '@/types/api'

import ThresholdEditor from '@/components/ThresholdEditor.vue'

const props = defineProps<{
  entry: ModelRegistryEntryResponse
  threshold: number | null
  thresholdSource: string | null
  saving?: boolean
}>()

const emit = defineEmits<{ (e: 'save', category: string, value: number): void }>()

const badgeClass = computed(() => {
  if (props.entry.status === 'TRAINING_FAILED') return 'is-failed'
  if (props.entry.status === 'PENDING_CONFIRM') return 'is-pending'
  return 'is-neutral'
})

function handleSave(category: string, value: number) {
  emit('save', category, value)
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.model-manage-card {
  position: relative;
  padding: 18px;
  overflow: hidden;
}

.top-line {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.card-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.category-name {
  color: $text-primary;
  font-size: 16px;
  font-weight: 600;
}

.available-badge {
  padding: 3px 12px;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 600;
  color: $color-normal;
  background: rgba(82, 224, 193, 0.12);
  box-shadow: 0 0 10px rgba(82, 224, 193, 0.2);
}

.status-badge {
  padding: 3px 12px;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 600;

  &.is-pending {
    color: #f0a35b;
    background: rgba(240, 163, 91, 0.12);
  }

  &.is-failed {
    color: $color-anomaly;
    background: rgba(255, 107, 91, 0.12);
  }

  &.is-neutral {
    color: $text-secondary;
    background: rgba(138, 147, 166, 0.12);
  }
}

.info-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 14px;
}

.info-row {
  display: flex;
  gap: 16px;
  padding: 10px 12px;
  background: rgba(30, 35, 48, 0.7);
  border: 1px solid $border-panel;
  border-radius: 6px;
}

.info-label {
  width: 90px;
  flex-shrink: 0;
  color: $text-secondary;
  font-size: 13px;
}

.info-value {
  color: $text-primary;
  font-size: 13px;
  word-break: break-all;

  &.path {
    color: $text-secondary;
    font-size: 12px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.metrics-link {
  margin-top: 12px;
}

.unavailable-box {
  padding: 20px 14px;
  border: 1px dashed $border-panel;
  border-radius: 6px;
  text-align: center;
}

.experimental-box {
  .experiment-desc {
    margin: 4px 0 0;
    padding: 10px 12px;
    border: 1px solid rgba(230, 162, 60, 0.35);
    border-radius: 6px;
    background: rgba(230, 162, 60, 0.08);
    color: #e6a23c;
    font-size: 12px;
    line-height: 1.6;
  }
}

.unavailable-text {
  color: $text-secondary;
  font-size: 13px;
}

.failure-text {
  margin-top: 8px;
  color: $color-anomaly;
  font-size: 12px;
  word-break: break-all;
}
</style>