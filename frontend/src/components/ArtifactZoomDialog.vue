<template>
  <el-dialog
    :model-value="modelValue"
    :title="title"
    width="70%"
    top="6vh"
    append-to-body
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <div class="zoom-body">
      <img :src="url" :alt="title" />
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
defineProps<{
  modelValue: boolean
  title: string
  url: string
}>()

defineEmits<{ (e: 'update:modelValue', value: boolean): void }>()
</script>

<style scoped lang="scss">
.zoom-body {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #10121a;
  border-radius: 6px;
  overflow: hidden;

  img {
    display: block;
    max-width: 100%;
    max-height: 68vh;
    object-fit: contain;
  }
}
</style>