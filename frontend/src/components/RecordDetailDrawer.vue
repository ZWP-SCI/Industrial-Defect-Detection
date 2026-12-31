<template>
  <el-drawer
    :model-value="modelValue"
    title="检测记录详情"
    size="46%"
    append-to-body
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <PageLoading v-if="loading" />
    <div v-else-if="detail" class="drawer-body">
      <div class="detail-grid">
        <div class="detail-item">
          <span class="detail-label">图片名称</span>
          <span class="detail-value">{{ detail.imageName }}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">产品类别</span>
          <span class="detail-value">{{ detail.category }}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">判定结果</span>
          <GlowBadge :label="detail.predLabel" />
        </div>
        <div class="detail-item">
          <span class="detail-label">异常分数</span>
          <span class="detail-value num">{{ detail.predScore.toFixed(6) }}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">判定阈值快照</span>
          <span class="detail-value num">{{ detail.threshold.toFixed(4) }}</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">检测耗时</span>
          <span class="detail-value num">{{ (detail.inferenceTime / 1000).toFixed(1) }} 秒</span>
        </div>
        <div class="detail-item">
          <span class="detail-label">检测时间</span>
          <span class="detail-value num">{{ formatTime(detail.detectedAt) }}</span>
        </div>
        <div v-if="detail.maskAreaRatio !== null" class="detail-item">
          <span class="detail-label">掩码面积比例</span>
          <span class="detail-value num">{{ (detail.maskAreaRatio * 100).toFixed(2) }}%</span>
        </div>
        <div v-if="detail.anomalyMapStats" class="detail-item">
          <span class="detail-label">异常分数矩阵</span>
          <span class="detail-value num">
            最小 {{ detail.anomalyMapStats.minValue.toFixed(4) }} /
            最大 {{ detail.anomalyMapStats.maxValue.toFixed(4) }} /
            均值 {{ detail.anomalyMapStats.meanValue.toFixed(4) }}
          </span>
        </div>
      </div>

      <div class="drawer-views">
        <div v-for="view in views" :key="view.title" class="view-cell">
          <img
            :src="view.url"
            :alt="view.title"
            loading="lazy"
            @error="view.failed = true"
          />
          <div v-if="view.failed" class="view-failed">结果图片缺失/加载失败</div>
          <span class="view-title">{{ view.title }}</span>
        </div>
      </div>
    </div>
    <EmptyState v-else title="记录加载失败" description="该检测记录不存在或已被移除" />
  </el-drawer>
</template>

<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { getRecordDetail } from '@/api/records'
import type { RecordDetailResponse } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const props = defineProps<{
  modelValue: boolean
  recordId: string
}>()

defineEmits<{ (e: 'update:modelValue', value: boolean): void }>()

const detail = ref<RecordDetailResponse | null>(null)
const loading = ref(false)

const views = reactive(
  [] as { title: string; url: string; failed: boolean }[],
)


watch(
  () => [props.modelValue, props.recordId] as const,
  async ([visible, recordId]) => {
    if (!visible || !recordId) return
    loading.value = true
    detail.value = null
    try {
      detail.value = await getRecordDetail(recordId)
      views.splice(
        0,
        views.length,
        ...[
          { title: '原始图片', url: detail.value.artifacts.originalImage, failed: false },
          { title: '异常热力图', url: detail.value.artifacts.anomalyHeatmap, failed: false },
          { title: '预测掩码', url: detail.value.artifacts.predMask, failed: false },
          { title: '缺陷叠加', url: detail.value.artifacts.maskOverlay, failed: false },
        ],
      )
    } catch {
      detail.value = null
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)

function formatTime(value: string) {
  return value.replace('T', ' ')
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.drawer-body {
  display: flex;
  flex-direction: column;
  gap: $gap-section;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 14px;
  background: rgba(30, 35, 48, 0.7);
  border: 1px solid $border-panel;
  border-radius: 6px;
}

.detail-label {
  color: $text-secondary;
  font-size: 12px;
}

.detail-value {
  color: $text-primary;
  font-size: 14px;
  word-break: break-all;
}

.drawer-views {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: $gap-card;
}

.view-cell {
  position: relative;

  img {
    display: block;
    width: 100%;
    max-height: 200px;
    object-fit: contain;
    border-radius: 6px;
    background: #10121a;
  }
}

.view-failed {
  padding: 24px;
  text-align: center;
  color: $text-secondary;
  font-size: 13px;
  background: #10121a;
  border-radius: 6px;
}

.view-title {
  display: block;
  margin-top: 6px;
  text-align: center;
  color: $text-secondary;
  font-size: 12px;
}
</style>