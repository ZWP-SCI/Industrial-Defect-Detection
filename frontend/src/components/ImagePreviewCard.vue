<template>
  <div class="preview-card panel-card">
    <div class="preview-image-wrap">
      <img :src="previewUrl" alt="预览图" class="preview-image" />
    </div>
    <div class="preview-info">
      <p class="info-name" :title="file.name">{{ file.name }}</p>
      <p class="info-meta num">大小 {{ formatSize(file.size) }} · {{ imageWidth }}×{{ imageHeight }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

const props = defineProps<{
  file: File
  previewUrl: string
}>()

const imageWidth = ref(0)
const imageHeight = ref(0)

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

onMounted(() => {
  const img = new Image()
  img.onload = () => {
    imageWidth.value = img.width
    imageHeight.value = img.height
  }
  img.src = props.previewUrl
})
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.preview-card {
  padding: 12px;
}

.preview-image-wrap {
  border-radius: 6px;
  overflow: hidden;
  background: #10121a;
}

.preview-image {
  display: block;
  width: 100%;
  max-height: 260px;
  object-fit: contain;
}

.preview-info {
  margin-top: 10px;
}

.info-name {
  color: $text-primary;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.info-meta {
  margin-top: 6px;
  color: $text-secondary;
  font-size: 12px;
}
</style>