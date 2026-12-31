<template>
  <div class="scope-notice panel-card">
    <div class="notice-row">
      <el-icon :size="15"><InfoFilled /></el-icon>
      <span>评估范围：{{ metrics.datasetScope }}</span>
    </div>
    <div class="notice-row">
      <el-icon :size="15"><InfoFilled /></el-icon>
      <span>Pixel AUROC 口径：{{ metrics.pixelAurocScope }}</span>
    </div>
    <div class="notice-row warn">
      <el-icon :size="15"><WarningFilled /></el-icon>
      <span>
        以上指标为离线评估实验结论，不构成对任意上传图片检测效果的保证。
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { InfoFilled, WarningFilled } from '@element-plus/icons-vue'
import type { ModelMetricsResponse } from '@/types/api'

defineProps<{ metrics: ModelMetricsResponse }>()
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.scope-notice {
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.notice-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: $text-secondary;
  font-size: 13px;
  line-height: 1.6;

  .el-icon {
    color: $accent;
    margin-top: 2px;
  }

  &.warn .el-icon {
    color: #f0a35b;
  }
}
</style>