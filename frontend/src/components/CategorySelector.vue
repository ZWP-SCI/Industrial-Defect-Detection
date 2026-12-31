<template>
  <el-select
    :model-value="modelValue"
    :placeholder="selectableOptions.length ? '请选择产品类别' : mode === 'experimental' ? '暂无待确认的实验模型' : '暂无可用类别'"
    class="category-selector"
    @update:model-value="$emit('update:modelValue', $event as Category)"
  >
    <el-option
      v-for="option in selectableOptions"
      :key="option.name"
      :label="option.name"
      :value="option.name"
    >
      <span class="option-row">
        <span>{{ option.name }}</span>
        <span v-if="option.experimental" class="experimental-tag">实验模型</span>
      </span>
    </el-option>
  </el-select>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { Category, CategorySettingsItem, DetectionMode } from '@/types/api'

const props = defineProps<{
  modelValue: Category | ''
  options: CategorySettingsItem[]
  mode: DetectionMode
}>()

defineEmits<{ (e: 'update:modelValue', value: Category): void }>()

// 正式检测：仅 AVAILABLE 类别；实验检测：仅实验类别中已就绪（PENDING_CONFIRM）的模型
const selectableOptions = computed(() => {
  if (props.mode === 'experimental') {
    return props.options.filter(
      (option) => option.experimental && option.experimentalReady,
    )
  }
  return props.options.filter((option) => option.available)
})
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.category-selector {
  width: 220px;

  :deep(.el-select__wrapper) {
    background: rgba(30, 35, 48, 0.7);
    box-shadow: 0 0 0 1px $border-panel inset;
  }
}

.option-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.experimental-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 3px;
  color: #e6a23c;
  border: 1px solid rgba(230, 162, 60, 0.5);
  background: rgba(230, 162, 60, 0.12);
}
</style>
