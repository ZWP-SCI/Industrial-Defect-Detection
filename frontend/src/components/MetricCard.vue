<template>
  <div class="metric-card panel-card">
    <div class="glow-line top-line"></div>
    <div class="metric-title">{{ title }}</div>
    <div class="metric-value num">
      <template v-if="value === null || value === undefined">暂无数据</template>
      <template v-else-if="ratio">{{ value.toFixed(4) }}</template>
      <template v-else>{{ value }}</template>
    </div>
  </div>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string
    value?: number | null
    ratio?: boolean
  }>(),
  { value: null, ratio: true },
)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.metric-card {
  position: relative;
  padding: 18px;
  overflow: hidden;

  .top-line {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
  }
}

.metric-title {
  color: $text-secondary;
  font-size: 13px;
}

.metric-value {
  margin-top: 10px;
  font-size: 24px;
  font-weight: 700;
  color: $accent;

  &:has(+ .missing) {
    color: $text-secondary;
  }
}
</style>