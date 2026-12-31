<template>
  <div
    class="upload-zone"
    :class="{ 'is-disabled': disabled, 'is-dragover': dragover }"
    @click="!disabled && fileInput?.click()"
    @dragover.prevent="!disabled && (dragover = true)"
    @dragleave="dragover = false"
    @drop.prevent="handleDrop"
  >
    <input
      ref="fileInput"
      type="file"
      accept=".png,.jpg,.jpeg,.bmp"
      hidden
      @change="handleChange"
    />
    <div class="zone-inner">
      <el-icon :size="40" class="zone-icon"><UploadFilled /></el-icon>
      <p class="zone-title">点击选择或拖拽图片到此处</p>
      <p class="zone-desc">支持 png / jpg / jpeg / bmp，大小不超过 {{ maxUploadSizeMb }} MB</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'

const props = defineProps<{
  disabled?: boolean
  maxUploadSizeMb: number
}>()

const emit = defineEmits<{ (e: 'select', file: File): void }>()

const fileInput = ref<HTMLInputElement>()
const dragover = ref(false)

function handleChange(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files?.length) {
    emit('select', input.files[0])
  }
  input.value = ''
}

function handleDrop(event: DragEvent) {
  dragover.value = false
  if (props.disabled) return
  if (event.dataTransfer?.files.length) {
    emit('select', event.dataTransfer.files[0])
  }
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.upload-zone {
  border: 1px dashed $border-panel;
  border-radius: $radius-card;
  background: rgba(30, 35, 48, 0.5);
  cursor: pointer;
  transition: border-color 0.25s ease, box-shadow 0.25s ease;

  &:hover:not(.is-disabled) {
    border-color: rgba(54, 207, 201, 0.55);
    box-shadow: 0 0 14px rgba(54, 207, 201, 0.15);
  }

  &.is-dragover {
    border-color: $accent;
    box-shadow: 0 0 16px rgba(54, 207, 201, 0.25);
  }

  &.is-disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}

.zone-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 24px;
  text-align: center;
}

.zone-icon {
  color: $accent;
}

.zone-title {
  margin-top: 14px;
  color: $text-primary;
  font-size: 14px;
}

.zone-desc {
  margin-top: 8px;
  color: $text-secondary;
  font-size: 12px;
}
</style>