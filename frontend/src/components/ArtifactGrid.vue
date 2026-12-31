<template>
  <div>
    <HeatmapLegend />
    <div class="artifact-grid">
      <div
        v-for="item in views"
        :key="item.key"
        class="artifact-cell panel-card"
        @click="zoom(item)"
      >
        <div class="cell-image-wrap">
          <img
            :src="item.url"
            :alt="item.title"
            class="cell-image"
            loading="lazy"
            @error="handleError(item)"
            @load="item.failed = false"
          />
          <div v-if="item.failed" class="cell-failed" @click.stop="retry(item)">
            <p>结果图片缺失/加载失败</p>
            <p class="retry-hint">点击重试</p>
          </div>
        </div>
        <div class="cell-title">{{ item.title }}</div>
      </div>
    </div>

    <ArtifactZoomDialog v-model="zoomVisible" :title="zoomTitle" :url="zoomUrl" />
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import type { ArtifactUrls } from '@/types/api'
import HeatmapLegend from '@/components/HeatmapLegend.vue'
import ArtifactZoomDialog from '@/components/ArtifactZoomDialog.vue'

const props = defineProps<{ artifacts: ArtifactUrls }>()

interface ViewItem {
  key: string
  title: string
  url: string
  failed: boolean
}

const views = reactive<ViewItem[]>([
  { key: 'original', title: '原始图片', url: props.artifacts.originalImage, failed: false },
  { key: 'heatmap', title: '异常热力图', url: props.artifacts.anomalyHeatmap, failed: false },
  { key: 'mask', title: '预测缺陷掩码', url: props.artifacts.predMask, failed: false },
  { key: 'overlay', title: '缺陷区域叠加图', url: props.artifacts.maskOverlay, failed: false },
])

const zoomVisible = ref(false)
const zoomTitle = ref('')
const zoomUrl = ref('')

function handleError(item: ViewItem) {
  item.failed = true
}

function retry(item: ViewItem) {
  item.failed = false
  item.url = `${props.artifacts[item.key as keyof ArtifactUrls]}?retry=${Date.now()}`
}

function zoom(item: ViewItem) {
  if (item.failed) return
  zoomTitle.value = item.title
  zoomUrl.value = item.url
  zoomVisible.value = true
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.artifact-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: $gap-card;
}

.artifact-cell {
  padding: 12px;
  cursor: zoom-in;
}

.cell-image-wrap {
  position: relative;
  border-radius: 6px;
  overflow: hidden;
  background: #10121a;
  min-height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.cell-image {
  display: block;
  width: 100%;
  max-height: 300px;
  object-fit: contain;
}

.cell-failed {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: rgba(16, 18, 26, 0.92);
  color: $text-secondary;
  font-size: 13px;
  cursor: pointer;

  .retry-hint {
    color: $accent;
  }
}

.cell-title {
  margin-top: 10px;
  text-align: center;
  color: $text-primary;
  font-size: 13px;
}
</style>