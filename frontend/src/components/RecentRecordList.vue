<template>
  <div>
    <EmptyState
      v-if="records.length === 0"
      title="暂无检测记录"
      description="去上传图片开始第一次检测吧"
    >
      <el-button type="primary" @click="$router.push('/detect')">前往智能检测</el-button>
    </EmptyState>
    <div v-else class="record-list">
      <div
        v-for="record in records"
        :key="record.recordId"
        class="record-item"
        @click="$router.push(`/visualization/${record.recordId}`)"
      >
        <GlowBadge :label="record.predLabel" />
        <span class="record-name" :title="record.imageName">{{ record.imageName }}</span>
        <span class="record-score num">分数 {{ record.predScore.toFixed(4) }}</span>
        <span class="record-time num">{{ formatTime(record.detectedAt) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { RecordItem } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

defineProps<{ records: RecordItem[] }>()

function formatTime(value: string) {
  return value.replace('T', ' ')
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.record-list {
  display: flex;
  flex-direction: column;
}

.record-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 8px;
  border-bottom: 1px solid $border-panel;
  cursor: pointer;
  transition: background 0.25s ease;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: rgba(54, 207, 201, 0.06);
  }
}

.record-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: $text-primary;
}

.record-score {
  color: $text-secondary;
  font-size: 13px;
}

.record-time {
  color: $text-secondary;
  font-size: 13px;
  width: 150px;
  text-align: right;
}
</style>