<template>
  <div class="dashboard">
    <div class="category-filter-row">
      <span class="filter-label">统计类别</span>
      <el-radio-group
        :model-value="category"
        @update:model-value="handleCategoryChange($event as CategoryFilter)"
      >
        <el-radio-button value="all">全部</el-radio-button>
        <el-radio-button value="bottle">bottle</el-radio-button>
        <el-radio-button value="capsule">capsule</el-radio-button>
        <el-radio-button value="metal_nut">metal_nut</el-radio-button>
      </el-radio-group>
    </div>

    <div class="stat-row">
      <StatCard title="检测总数" :value="overview?.totalCount" type="total" />
      <StatCard title="正常数量" :value="overview?.normalCount" type="normal" />
      <StatCard title="异常数量" :value="overview?.anomalyCount" type="anomaly" />
    </div>

    <div class="chart-row">
      <div class="panel-card chart-panel">
        <div class="panel-title">检测结果占比</div>
        <ResultPieChart v-if="overview" :data="overview" />
        <PageLoading v-else />
      </div>
      <div class="panel-card chart-panel">
        <div class="panel-title">近 14 日检测趋势</div>
        <TrendChart v-if="overview" :data="overview" />
        <PageLoading v-else />
      </div>
    </div>

    <div class="panel-card">
      <div class="panel-title">最近检测记录</div>
      <RecentRecordList v-if="overview" :records="overview.recentRecords" />
      <PageLoading v-else />
    </div>

    <EmptyState
      v-if="overview && overview.totalCount === 0 && category !== 'all'"
      title="该类别暂无检测记录"
      description="前往智能检测页上传该类别产品图片"
    >
      <el-button type="primary" @click="$router.push('/detect')">前往智能检测</el-button>
    </EmptyState>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getStatsOverview } from '@/api/stats'
import type { CategoryFilter, StatsOverviewResponse } from '@/types/api'
import StatCard from '@/components/StatCard.vue'
import ResultPieChart from '@/components/ResultPieChart.vue'
import TrendChart from '@/components/TrendChart.vue'
import RecentRecordList from '@/components/RecentRecordList.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const category = ref<CategoryFilter>('all')
const overview = ref<StatsOverviewResponse | null>(null)

async function loadOverview() {
  try {
    overview.value = await getStatsOverview(category.value)
  } catch {
    ElMessage.error('统计数据加载失败，请检查后端服务')
  }
}

function handleCategoryChange(value: CategoryFilter) {
  category.value = value
  overview.value = null
  loadOverview()
}

onMounted(loadOverview)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.dashboard {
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

.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: $gap-card;
}

.chart-row {
  display: grid;
  grid-template-columns: 1fr 1.4fr;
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

.panel-card {
  padding: 16px;
}
</style>