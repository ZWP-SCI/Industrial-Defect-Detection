<template>
  <div class="empty-state">
    <el-icon :size="44" class="empty-icon"><Box /></el-icon>
    <p class="empty-title">{{ title }}</p>
    <p v-if="description" class="empty-desc">{{ description }}</p>
    <div class="empty-action">
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
import { Box } from '@element-plus/icons-vue'

withDefaults(
  defineProps<{
    title: string
    description?: string
  }>(),
  { description: '' },
)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  text-align: center;
}

.empty-icon {
  color: $text-secondary;
  opacity: 0.6;
}

.empty-title {
  margin-top: 14px;
  color: $text-primary;
  font-size: 15px;
}

.empty-desc {
  margin-top: 8px;
  color: $text-secondary;
  font-size: 13px;
}

.empty-action {
  margin-top: 16px;
}
</style>