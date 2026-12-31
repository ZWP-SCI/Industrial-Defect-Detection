<template>
  <div class="detect-view">
    <div class="detect-main panel-card">
      <div class="panel-title">智能缺陷检测</div>

      <div class="mode-row">
        <span class="category-label">检测模式</span>
        <el-radio-group v-model="detectionMode" @change="handleModeChange">
          <el-radio-button value="official">正式检测</el-radio-button>
          <el-radio-button value="experimental">实验检测</el-radio-button>
        </el-radio-group>
        <span class="mode-hint">{{ modeHint }}</span>
      </div>

      <div v-if="isExperimental" class="experimental-notice" :class="{ 'is-empty': !experimentalCategories.length }">
        <el-icon :size="15"><WarningFilled /></el-icon>
        <span v-if="experimentalCategories.length">
          当前使用 {{ experimentalCategories.join(' / ') }} 实验模型，检测结果仅供实验研究和系统功能验证，不代表正式生产检测能力。
        </span>
        <span v-else>当前没有待确认的实验模型，所有已接入类别均已在「正式检测」模式下提供。</span>
      </div>

      <ModelScopeNotice v-if="selectedCategory" :category="selectedCategory" />

      <div class="detect-layout">
        <div class="upload-side">
          <div class="category-row">
            <span class="category-label">产品类别</span>
            <CategorySelector
              v-model="selectedCategory"
              :options="settingsStore.settings?.categories ?? []"
              :mode="detectionMode"
            />
          </div>

          <UploadZone
            :disabled="detecting || !selectedCategory"
            :max-upload-size-mb="maxUploadSizeMb"
            @select="handleSelect"
          />
          <ImagePreviewCard v-if="file" :file="file" :preview-url="previewUrl" />
          <el-button
            v-if="file"
            class="detect-btn"
            type="primary"
            :loading="detecting"
            :disabled="detecting"
            @click="handleDetect"
          >
            {{ detectButtonLabel }}
          </el-button>
        </div>

        <div class="result-side">
          <DetectResultPanel
            v-if="result"
            :result="result"
            @go-visualization="goVisualization"
          />
          <EmptyState
            v-else-if="!detecting"
            title="等待检测"
            description="选择产品类别并上传图片后点击「开始检测」，检测结果将在此展示"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { WarningFilled } from '@element-plus/icons-vue'
import { detect } from '@/api/detection'
import type { Category, DetectionMode, DetectionResultResponse } from '@/types/api'
import { useSettingsStore } from '@/stores/settings'
import { useDetectionStore } from '@/stores/detection'
import UploadZone from '@/components/UploadZone.vue'
import ImagePreviewCard from '@/components/ImagePreviewCard.vue'
import DetectResultPanel from '@/components/DetectResultPanel.vue'
import ModelScopeNotice from '@/components/ModelScopeNotice.vue'
import CategorySelector from '@/components/CategorySelector.vue'
import EmptyState from '@/components/EmptyState.vue'

const ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg', 'bmp']

const router = useRouter()
const settingsStore = useSettingsStore()
const detectionStore = useDetectionStore()

const detectionMode = ref<DetectionMode>('official')
const selectedCategory = ref<Category | ''>('')
const file = ref<File | null>(null)
const previewUrl = ref('')
const detecting = ref(false)
const slowLoading = ref(false)
const result = ref<DetectionResultResponse | null>(null)
let loadingTimer: number | undefined

const isExperimental = computed(() => detectionMode.value === 'experimental')

/** 各模式下可选类别（与 CategorySelector 的过滤规则一致，用于提示文案） */
const allCategories = computed(() => settingsStore.settings?.categories ?? [])
const officialCategories = computed(() =>
  allCategories.value.filter((item) => item.available).map((item) => item.name),
)
const experimentalCategories = computed(() =>
  allCategories.value
    .filter((item) => item.experimental && item.experimentalReady)
    .map((item) => item.name),
)

const modeHint = computed(() =>
  isExperimental.value
    ? experimentalCategories.value.length
      ? `仅可选择待人工确认的实验类别（${experimentalCategories.value.join(' / ')}）`
      : '当前没有待确认的实验模型'
    : `使用已通过正式验收的生产模型（${officialCategories.value.join(' / ')}）`,
)

const maxUploadSizeMb = computed(() => settingsStore.settings?.maxUploadSizeMb ?? 20)

const detectButtonLabel = computed(() => {
  if (!detecting.value) return '开始检测'
  return slowLoading.value
    ? '模型加载中…（首次使用该类别约需 30 秒）'
    : '模型推理中…'
})

function selectableCategories(): Category[] {
  const categories = allCategories.value
  return categories
    .filter((item) =>
      isExperimental.value
        ? item.experimental && item.experimentalReady
        : item.available,
    )
    .map((item) => item.name)
}

onMounted(() => {
  if (!settingsStore.loaded) {
    settingsStore.load().catch(() => {})
  }
  const lastUsed = localStorage.getItem('last-used-category') as Category | null
  if (lastUsed && selectableCategories().includes(lastUsed)) {
    selectedCategory.value = lastUsed
  }
})

function handleSelect(selected: File) {
  if (!selectedCategory.value) {
    ElMessage.warning('请先选择产品类别')
    return
  }
  const ext = selected.name.split('.').pop()?.toLowerCase() ?? ''
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    ElMessage.error('仅支持 png / jpg / jpeg / bmp 格式图片')
    return
  }
  if (selected.size > maxUploadSizeMb.value * 1024 * 1024) {
    ElMessage.error(`图片大小超过上限 ${maxUploadSizeMb.value} MB`)
    return
  }
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
  }
  file.value = selected
  previewUrl.value = URL.createObjectURL(selected)
  result.value = null
}

function resetSelection() {
  selectedCategory.value = ''
  file.value = null
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
  result.value = null
}

function handleSelectCategoryChange() {
  file.value = null
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
  result.value = null
}

/** 切换检测模式时清空类别选择，防止跨模式的类别误用 */
function handleModeChange() {
  resetSelection()
}

watch(selectedCategory, handleSelectCategoryChange)

async function handleDetect() {
  if (!file.value || detecting.value) return
  if (!selectedCategory.value) {
    ElMessage.warning('请先选择产品类别')
    return
  }

  detecting.value = true
  slowLoading.value = false
  loadingTimer = window.setTimeout(() => {
    slowLoading.value = true
  }, 3000)

  try {
    result.value = await detect(
      file.value,
      selectedCategory.value,
      detectionMode.value,
    )
    detectionStore.setResult(result.value)
    localStorage.setItem('last-used-category', selectedCategory.value)
  } catch (error) {
    result.value = null
    const errCode = (error as { response?: { data?: { code?: number } } })?.response
      ?.data?.code
    if (errCode === 40007 || errCode === 40008 || errCode === 40009 || errCode === 40011) {
      // 类别与模式不兼容（如实验模型状态变化），刷新设置并重置选择
      settingsStore.load().catch(() => {})
      resetSelection()
    }
  } finally {
    if (loadingTimer) {
      window.clearTimeout(loadingTimer)
      loadingTimer = undefined
    }
    detecting.value = false
    slowLoading.value = false
  }
}

function goVisualization() {
  if (result.value) {
    router.push(`/visualization/${result.value.recordId}`)
  }
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.detect-view {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
}

.panel-card {
  padding: 16px;
}

.panel-title {
  color: $text-primary;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
}

.mode-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.mode-hint {
  color: $text-secondary;
  font-size: 12px;
}

.experimental-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  margin-bottom: 12px;
  border: 1px solid rgba(230, 162, 60, 0.45);
  border-radius: 6px;
  background: rgba(230, 162, 60, 0.1);
  color: #e6a23c;
  font-size: 13px;

  .el-icon {
    flex-shrink: 0;
  }

  &.is-empty {
    border-color: var(--el-border-color);
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }
}

.detect-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: $gap-section;
  margin-top: 16px;
}

.upload-side {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
}

.category-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.category-label {
  color: $text-secondary;
  font-size: 13px;
  width: 70px;
}

.detect-btn {
  width: 100%;
}

.result-side {
  min-height: 320px;
}
</style>
