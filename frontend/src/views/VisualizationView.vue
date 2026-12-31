<template>
  <div class="viz-view">
    <template v-if="mode === 'single'">
      <SummaryBar v-if="detail" :detail="detail" />
      <ArtifactGrid v-if="detail" :artifacts="detail.artifacts" />
      <PageLoading v-if="loading" />
      <EmptyState
        v-if="!loading && !detail && !recordId"
        title="尚未选择检测记录"
        description="请从智能检测页或检测历史进入可视化分析"
      >
        <el-button type="primary" @click="$router.push('/history')">前往检测历史</el-button>
      </EmptyState>
    </template>

    <template v-else-if="mode === 'compare'">
      <CompareBoard :record-ids="compareIds" />
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getRecordDetail } from '@/api/records'
import type { RecordDetailResponse } from '@/types/api'
import { useDetectionStore } from '@/stores/detection'
import SummaryBar from '@/components/SummaryBar.vue'
import ArtifactGrid from '@/components/ArtifactGrid.vue'
import CompareBoard from '@/components/CompareBoard.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const detectionStore = useDetectionStore()

const detail = ref<RecordDetailResponse | null>(null)
const loading = ref(false)

const recordId = computed(() => (route.params.recordId as string) || '')
const compareIds = computed(() => {
  const raw = route.query.compare as string | undefined
  if (!raw) return []
  return raw.split(',').filter(Boolean).slice(0, 4)
})

const mode = computed(() => {
  if (compareIds.value.length >= 2) return 'compare'
  if (recordId.value) return 'single'
  return 'single'
})

async function loadDetail() {
  if (!recordId.value) {
    if (detectionStore.lastResult?.recordId === undefined) {
      detail.value = null
      return
    }
  }
  loading.value = true
  detail.value = null
  try {
    detail.value = await getRecordDetail(recordId.value)
  } catch {
    detail.value = null
  } finally {
    loading.value = false
  }
}

onMounted(loadDetail)
watch(recordId, loadDetail)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.viz-view {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
}
</style>