<template>
  <div class="scope-notice">
    <el-icon :size="15"><InfoFilled /></el-icon>
    <span>当前模型基于 MVTec AD {{ category }} 数据集训练，适用于该类别工业产品图片</span>
  </div>
</template>

<script setup lang="ts">
import { InfoFilled } from '@element-plus/icons-vue'

defineProps<{ category: string }>()
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.scope-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border: 1px solid rgba(91, 143, 249, 0.35);
  border-radius: 6px;
  background: rgba(91, 143, 249, 0.08);
  color: $text-secondary;
  font-size: 13px;

  .el-icon {
    color: $accent-partner;
  }
}
</style>