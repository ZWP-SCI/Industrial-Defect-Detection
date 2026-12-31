<template>
  <span class="glow-badge" :class="label === '正常' ? 'is-normal' : 'is-anomaly'">
    <span class="badge-dot"></span>
    {{ label }}
  </span>
</template>

<script setup lang="ts">
import type { PredLabel } from '@/types/api'

defineProps<{ label: PredLabel }>()
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.glow-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 3px 12px;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 600;

  .badge-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: currentColor;
    box-shadow: 0 0 8px currentColor;
  }

  &.is-normal {
    color: $color-normal;
    background: rgba(82, 224, 193, 0.12);
    box-shadow: 0 0 10px rgba(82, 224, 193, 0.2);
  }

  &.is-anomaly {
    color: $color-anomaly;
    background: rgba(255, 107, 91, 0.12);
    box-shadow: 0 0 10px rgba(255, 107, 91, 0.25);
  }
}
</style>