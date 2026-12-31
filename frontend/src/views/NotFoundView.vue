<template>
  <div class="not-found">
    <EmptyState title="页面不存在" description="您访问的页面不存在或已被移除">
      <el-button type="primary" @click="$router.push('/')">返回系统首页</el-button>
    </EmptyState>
  </div>
</template>

<script setup lang="ts">
import EmptyState from '@/components/EmptyState.vue'
</script>

<style scoped lang="scss">
.not-found {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
}
</style>