<template>
  <div class="history-view">
    <div class="panel-card">
      <FilterBar
        v-model:label="filterLabel"
        v-model:category="filterCategory"
        v-model:date-range="dateRange"
        :loading="loading"
        @search="handleSearch"
        @reset="handleReset"
      />
      <RecordTable
        :records="pageData.records"
        :loading="loading"
        :selected-ids="selectedIds"
        @row-click="openDetail"
        @selection-change="handleSelectionChange"
      />
      <div class="table-footer">
        <div class="compare-action">
          <el-button
            type="primary"
            :disabled="selectedIds.length < 2 || selectedIds.length > 4"
            @click="goCompare"
          >
            对比所选（{{ selectedIds.length }}/4）
          </el-button>
          <span v-if="selectedIds.length > 4" class="compare-hint">最多选择 4 条记录</span>
        </div>
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="pageData.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          background
          @current-change="loadRecords"
          @size-change="handleSizeChange"
        />
      </div>
    </div>

    <RecordDetailDrawer v-model="drawerVisible" :record-id="activeRecordId" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getRecords } from '@/api/records'
import type { CategoryFilter, RecordPageResponse } from '@/types/api'
import FilterBar from '@/components/FilterBar.vue'
import RecordTable from '@/components/RecordTable.vue'
import RecordDetailDrawer from '@/components/RecordDetailDrawer.vue'

const router = useRouter()

const page = ref(1)
const pageSize = ref(10)
const filterLabel = ref<'all' | 'normal' | 'anomaly'>('all')
const filterCategory = ref<CategoryFilter>('all')
const dateRange = ref<[string, string] | null>(null)
const loading = ref(false)
const selectedIds = ref<string[]>([])
const drawerVisible = ref(false)
const activeRecordId = ref('')

const pageData = reactive<RecordPageResponse>({
  total: 0,
  page: 1,
  pageSize: 10,
  records: [],
})

async function loadRecords() {
  loading.value = true
  try {
    const result = await getRecords({
      page: page.value,
      pageSize: pageSize.value,
      label: filterLabel.value,
      category: filterCategory.value,
      startTime: dateRange.value?.[0],
      endTime: dateRange.value?.[1],
    })
    pageData.total = result.total
    pageData.page = result.page
    pageData.pageSize = result.pageSize
    pageData.records = result.records
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadRecords()
}

function handleReset() {
  filterLabel.value = 'all'
  filterCategory.value = 'all'
  dateRange.value = null
  page.value = 1
  loadRecords()
}

function handleSizeChange() {
  page.value = 1
  loadRecords()
}

function handleSelectionChange(ids: string[]) {
  selectedIds.value = ids
}

function openDetail(recordId: string) {
  activeRecordId.value = recordId
  drawerVisible.value = true
}

function goCompare() {
  router.push(`/visualization?compare=${selectedIds.value.join(',')}`)
}

onMounted(loadRecords)
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.panel-card {
  padding: 16px;
}

.table-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  flex-wrap: wrap;
  gap: 12px;
}

.compare-action {
  display: flex;
  align-items: center;
  gap: 10px;
}

.compare-hint {
  color: $color-anomaly;
  font-size: 12px;
}
</style>