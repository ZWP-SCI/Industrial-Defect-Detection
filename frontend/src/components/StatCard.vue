<template>
  <div class="stat-card panel-card" :class="`type-${type}`">
    <div class="glow-line top-line"></div>
    <div class="stat-title">
      <span v-if="type !== 'total'" class="glow-node" :class="`node-${type}`"></span>
      <span>{{ title }}</span>
    </div>
    <div class="stat-value num">
      <template v-if="value !== undefined">{{ value }}</template>
      <template v-else>—</template>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  value?: number
  type: 'total' | 'normal' | 'anomaly'
}>()
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.stat-card {
  position: relative;
  padding: 20px;
  overflow: hidden;

  .top-line {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
  }
}

.stat-title {
  display: flex;
  align-items: center;
  gap: 8px;
  color: $text-secondary;
  font-size: 13px;
}

.stat-value {
  margin-top: 12px;
  font-size: 32px;
  font-weight: 700;
  color: $text-primary;
}

.node-normal {
  background: $color-normal;
  box-shadow: 0 0 8px rgba(82, 224, 193, 0.75);
}

.node-anomaly {
  background: $color-anomaly;
  box-shadow: 0 0 8px rgba(255, 107, 91, 0.75);
}

.type-normal .stat-value {
  color: $color-normal;
}

.type-anomaly .stat-value {
  color: $color-anomaly;
}
</style>