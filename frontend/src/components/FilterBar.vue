<template>
  <div class="filter-bar">
    <el-select
      :model-value="category"
      class="category-filter"
      @update:model-value="$emit('update:category', $event as CategoryFilter)"
    >
      <el-option label="全部类别" value="all" />
      <el-option label="bottle" value="bottle" />
      <el-option label="capsule" value="capsule" />
      <el-option label="metal_nut" value="metal_nut" />
    </el-select>

    <el-radio-group :model-value="label" @update:model-value="$emit('update:label', $event as Label)">
      <el-radio-button value="all">全部</el-radio-button>
      <el-radio-button value="normal">正常</el-radio-button>
      <el-radio-button value="anomaly">异常</el-radio-button>
    </el-radio-group>

    <el-date-picker
      :model-value="dateRange"
      type="daterange"
      range-separator="至"
      start-placeholder="开始日期"
      end-placeholder="结束日期"
      value-format="YYYY-MM-DD"
      :clearable="true"
      @update:model-value="$emit('update:dateRange', $event)"
    />

    <el-button type="primary" :loading="loading" @click="$emit('search')">查询</el-button>
    <el-button @click="$emit('reset')">重置</el-button>
  </div>
</template>

<script setup lang="ts">
import type { CategoryFilter } from '@/types/api'

type Label = 'all' | 'normal' | 'anomaly'

defineProps<{
  category: CategoryFilter
  label: Label
  dateRange: [string, string] | null
  loading?: boolean
}>()

defineEmits<{
  (e: 'update:category', value: CategoryFilter): void
  (e: 'update:label', value: Label): void
  (e: 'update:dateRange', value: [string, string] | null): void
  (e: 'search'): void
  (e: 'reset'): void
}>()
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.filter-bar {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.category-filter {
  width: 150px;

  :deep(.el-select__wrapper) {
    background: rgba(30, 35, 48, 0.7);
    box-shadow: 0 0 0 1px $border-panel inset;
  }
}
</style>