<template>
  <div class="performance-view">
    <div class="category-filter-row">
      <span class="filter-label">评估类别</span>
      <el-radio-group v-model="category" :disabled="loading" @change="loadMetrics">
        <el-radio-button value="bottle">bottle</el-radio-button>
        <el-radio-button value="capsule">
          capsule
          <span class="experimental-inline-tag">实验</span>
        </el-radio-button>
        <el-radio-button value="metal_nut">metal_nut</el-radio-button>
      </el-radio-group>
    </div>

    <div v-if="metrics?.experimental" class="experimental-metrics-notice">
      <el-icon :size="15"><WarningFilled /></el-icon>
      <span
        >以下为 Capsule 实验模型的离线评估指标（PENDING_CONFIRM），仅供实验参考，不计入正式模型性能统计。{{
          metrics.experimentalDescription ?? ''
        }}</span
      >
    </div>

    <template v-if="metrics && !isAllMissing">
      <div class="metric-grid">
        <MetricCard title="Accuracy" :value="metrics.accuracy" />
        <MetricCard title="Precision" :value="metrics.precision" />
        <MetricCard title="Recall" :value="metrics.recall" />
        <MetricCard title="F1" :value="metrics.f1" />
        <MetricCard title="Image AUROC" :value="metrics.imageAuroc" />
        <MetricCard title="Pixel AUROC" :value="metrics.pixelAuroc" />
        <MetricCard title="IoU" :value="metrics.iou" />
        <MetricCard title="评估图片数" :value="metrics.evaluatedImageCount" :ratio="false" />
      </div>

      <div class="chart-row">
        <div class="panel-card chart-panel">
          <div class="panel-title">分类指标对比</div>
          <ClassificationChart :metrics="metrics" />
        </div>
        <div class="panel-card chart-panel">
          <div class="panel-title">混淆矩阵</div>
          <ConfusionMatrixChart
            v-if="metrics.confusionMatrix"
            :matrix="metrics.confusionMatrix"
          />
          <EmptyState v-else title="混淆矩阵数据缺失" description="暂无数据" />
        </div>
      </div>

      <ScopeNotice :metrics="metrics" />
    </template>

    <PageLoading v-if="loading" />

    <EmptyState
      v-if="!loading && (!metrics || isAllMissing)"
      title="暂无数据"
      :description="
        metrics && isAllMissing
          ? '该类别模型尚未完成训练与评估'
          : '结果文件缺失或加载失败，请检查后端服务'
      "
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { WarningFilled } from '@element-plus/icons-vue'

import { getModelMetrics } from '@/api/metrics'
import type { Category, ModelMetricsResponse } from '@/types/api'
import MetricCard from '@/components/MetricCard.vue'
import ClassificationChart from '@/components/ClassificationChart.vue'
import ConfusionMatrixChart from '@/components/ConfusionMatrixChart.vue'
import ScopeNotice from '@/components/ScopeNotice.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()

const category = ref<Category>('bottle')
const metrics = ref<ModelMetricsResponse | null>(null)
const loading = ref(false)

const isAllMissing = computed(() => {
  if (!metrics.value) return false
  return (
    metrics.value.accuracy === null &&
    metrics.value.precision === null &&
    metrics.value.recall === null &&
    metrics.value.f1 === null
  )
})

async function loadMetrics() {
  loading.value = true
  metrics.value = null
  try {
    metrics.value = await getModelMetrics(category.value)
  } catch {
    metrics.value = null
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  const queryCategory = route.query.category as Category | undefined
  if (
    queryCategory === 'bottle' ||
    queryCategory === 'capsule' ||
    queryCategory === 'metal_nut'
  ) {
    category.value = queryCategory
  }
  loadMetrics()
})
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.performance-view {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
}

.category-filter-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.filter-label {
  color: $text-secondary;
  font-size: 13px;
}

.experimental-inline-tag {
  font-size: 10px;
  padding: 1px 5px;
  margin-left: 4px;
  border-radius: 3px;
  color: #e6a23c;
  border: 1px solid rgba(230, 162, 60, 0.5);
  background: rgba(230, 162, 60, 0.12);
}

.experimental-metrics-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border: 1px solid rgba(230, 162, 60, 0.45);
  border-radius: 6px;
  background: rgba(230, 162, 60, 0.1);
  color: #e6a23c;
  font-size: 13px;

  .el-icon {
    flex-shrink: 0;
  }
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $gap-card;
}

.chart-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: $gap-card;
}

.chart-panel {
  padding: 16px;
}

.panel-title {
  color: $text-primary;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
}
</style>