<template>
  <div v-loading="true" :element-loading-text="text" class="page-loading"></div>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    text?: string
  }>(),
  { text: '加载中…' },
)
</script>

<style scoped lang="scss">
.page-loading {
  min-height: 240px;
}
</style>