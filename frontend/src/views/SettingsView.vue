<template>
  <div class="settings-view">
    <PageLoading v-if="loading" />

    <template v-else-if="models && settings">
      <ModelManageCard
        v-for="entry in models.categories"
        :key="entry.name"
        :entry="entry"
        :threshold="thresholdOf(entry.name)"
        :threshold-source="thresholdSourceOf(entry.name)"
        :saving="saving"
        @save="handleSave"
      />

      <div class="global-card panel-card">
        <div class="glow-line top-line"></div>
        <div class="card-title">全局设置</div>
        <div class="info-list">
          <div class="info-row">
            <span class="info-label">模型类型</span>
            <span class="info-value">{{ settings.modelName }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">推理设备</span>
            <span class="info-value">{{ settings.inferenceDevice }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">上传大小上限</span>
            <span class="info-value num">{{ settings.maxUploadSizeMb }} MB</span>
          </div>
        </div>
      </div>
    </template>

    <EmptyState
      v-else
      title="模型信息加载失败"
      description="请检查后端服务与模型注册表"
    >
      <el-button type="primary" @click="loadAll">重试</el-button>
    </EmptyState>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getModels } from '@/api/models'
import { getSettings, updateThreshold } from '@/api/settings'
import type {
  Category,
  ModelListResponse,
  SystemSettingsResponse,
} from '@/types/api'
import ModelManageCard from '@/components/ModelManageCard.vue'
import PageLoading from '@/components/PageLoading.vue'
import EmptyState from '@/components/EmptyState.vue'

const models = ref<ModelListResponse | null>(null)
const settings = ref<SystemSettingsResponse | null>(null)
const loading = ref(false)
const saving = ref(false)

const settingsByCategory = computed(() => {
  const map = new Map<
    string,
    { threshold: number | null; thresholdSource: string | null }
  >()
  for (const item of settings.value?.categories ?? []) {
    map.set(item.name, {
      threshold: item.threshold,
      thresholdSource: item.thresholdSource,
    })
  }
  return map
})

function thresholdOf(name: Category) {
  return settingsByCategory.value.get(name)?.threshold ?? null
}

function thresholdSourceOf(name: Category) {
  return settingsByCategory.value.get(name)?.thresholdSource ?? ''
}

async function loadAll() {
  loading.value = true
  try {
    const [modelList, settingData] = await Promise.all([getModels(), getSettings()])
    models.value = modelList
    settings.value = settingData
  } catch {
    models.value = null
    settings.value = null
  } finally {
    loading.value = false
  }
}

async function handleSave(category: string, value: number) {
  saving.value = true
  try {
    settings.value = await updateThreshold(category as Category, value)
    models.value = await getModels()
    ElMessage.success(`阈值保存成功（${category} = ${value.toFixed(4)}）`)
  } catch {
    await loadAll()
  } finally {
    saving.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.settings-view {
  display: flex;
  flex-direction: column;
  gap: $gap-card;
  max-width: 960px;
}

.global-card {
  position: relative;
  padding: 18px;
  overflow: hidden;
}

.top-line {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.card-title {
  color: $text-primary;
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 14px;
}

.info-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-row {
  display: flex;
  gap: 16px;
  padding: 10px 12px;
  background: rgba(30, 35, 48, 0.7);
  border: 1px solid $border-panel;
  border-radius: 6px;
}

.info-label {
  width: 120px;
  flex-shrink: 0;
  color: $text-secondary;
  font-size: 13px;
}

.info-value {
  color: $text-primary;
  font-size: 13px;
}
</style>