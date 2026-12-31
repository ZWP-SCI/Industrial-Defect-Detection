<template>
  <div class="compare-board">
    <div class="compare-head panel-card">
      <span class="glow-node"></span>
      <span>多图对比模式 · 已选 {{ recordIds.length }} 条记录</span>
    </div>
    <PageLoading v-if="loading" />
    <div v-else class="compare-columns">
      <div v-for="item in details" :key="item.recordId" class="compare-column panel-card">
        <div class="column-head">
          <GlowBadge :label="item.predLabel" />
          <span class="column-name" :title="item.imageName">{{ item.imageName }}</span>
        </div>
        <div class="column-score num">异常分数 {{ item.predScore.toFixed(4) }}</div>
        <div
          v-for="view in columnViews(item.artifacts)"
          :key="view.title"
          class="column-view"
        >
          <img :src="view.url" :alt="view.title" loading="lazy" />
          <span class="view-title">{{ view.title }}</span>
        </div>
      </div>
    </div>
    <EmptyState
      v-if="!loading && details.length === 0"
      title="对比记录加载失败"
      description="请返回检测历史重新选择记录"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getRecordDetail } from '@/api/records'
import type { ArtifactUrls, RecordDetailResponse } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const props = defineProps<{ recordIds: string[] }>()

const details = ref<RecordDetailResponse[]>([])
const loading = ref(false)

function columnViews(artifacts: ArtifactUrls) {
  return [
    { title: '原始图片', url: artifacts.originalImage },
    { title: '异常热力图', url: artifacts.anomalyHeatmap },
    { title: '预测掩码', url: artifacts.predMask },
    { title: '缺陷叠加', url: artifacts.maskOverlay },
  ]
}

onMounted(async () => {
  loading.value = true
  try {
    const results = await Promise.all(
      props.recordIds.map((id) => getRecordDetail(id).catch(() => null)),
    )
    details.value = results.filter(
      (item): item is RecordDetailResponse => item !== null,
    )
  } finally {
    loading.value = false
  }
})
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.compare-board {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
}

.compare-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 18px;
  color: $text-primary;
  font-size: 14px;
}

.compare-columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: $gap-card;
  align-items: start;
}

.compare-column {
  padding: 14px;
}

.column-head {
  display: flex;
  align-items: center;
  gap: 10px;
}

.column-name {
  color: $text-primary;
  font-size: 13px;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.column-score {
  margin-top: 10px;
  color: $text-secondary;
  font-size: 13px;
}

.column-view {
  margin-top: 12px;

  img {
    display: block;
    width: 100%;
    max-height: 180px;
    object-fit: contain;
    border-radius: 6px;
    background: #10121a;
  }

  .view-title {
    display: block;
    margin-top: 6px;
    text-align: center;
    color: $text-secondary;
    font-size: 12px;
  }
}
</style>