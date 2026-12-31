<template>
  <div class="threshold-editor">
    <div class="current-row">
      <span class="current-label">生效阈值</span>
      <span class="current-value num">{{ threshold.toFixed(4) }}</span>
      <span class="source-tag">来源：{{ thresholdSource }}</span>
    </div>

    <div class="edit-row">
      <el-input-number
        v-model="inputValue"
        :min="0"
        :max="1"
        :step="0.01"
        :precision="4"
        :controls="false"
        placeholder="0 ～ 1"
        class="threshold-input"
      />
      <el-button type="primary" :loading="saving" :disabled="!isValid" @click="handleSave">
        保存
      </el-button>
    </div>
    <p v-if="inputValue !== null && !isValid" class="error-text">
      阈值必须为 0～1 之间的数值
    </p>
    <p class="tip">保存后新检测立即按新阈值判定，历史记录的判定结果不受影响</p>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'

const props = defineProps<{
  category: string
  threshold: number
  thresholdSource: string
  saving?: boolean
}>()

const emit = defineEmits<{ (e: 'save', category: string, value: number): void }>()

const inputValue = ref<number | null>(props.threshold)

watch(
  () => props.threshold,
  (value) => {
    inputValue.value = value
  },
)

const isValid = computed(
  () =>
    inputValue.value !== null &&
    inputValue.value !== undefined &&
    inputValue.value >= 0 &&
    inputValue.value <= 1,
)

function handleSave() {
  if (isValid.value && inputValue.value !== null) {
    emit('save', props.category, inputValue.value)
  }
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.current-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
}

.current-label {
  color: $text-secondary;
  font-size: 13px;
}

.current-value {
  color: $accent;
  font-size: 18px;
  font-weight: 700;
}

.source-tag {
  color: $text-secondary;
  font-size: 12px;
  padding: 3px 10px;
  border: 1px solid $border-panel;
  border-radius: 10px;
}

.edit-row {
  display: flex;
  gap: 12px;
  align-items: center;
}

.threshold-input {
  width: 200px;
}

.error-text {
  margin-top: 8px;
  color: $color-anomaly;
  font-size: 12px;
}

.tip {
  margin-top: 10px;
  color: $text-secondary;
  font-size: 12px;
}
</style>