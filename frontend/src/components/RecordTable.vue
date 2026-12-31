<template>
  <div>
    <el-table
      :data="records"
      :row-key="(row: RecordItem) => row.recordId"
      @row-click="(row: RecordItem) => $emit('row-click', row.recordId)"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="46" />
      <el-table-column prop="imageName" label="图片名称" min-width="170" show-overflow-tooltip />
      <el-table-column label="产品类别" width="130">
        <template #default="{ row }">
          <span class="category-cell">
            <span>{{ row.category }}</span>
            <span v-if="row.detectionMode === 'experimental'" class="experimental-tag">实验</span>
          </span>
        </template>
      </el-table-column>
      <el-table-column label="判定结果" width="110">
        <template #default="{ row }">
          <GlowBadge :label="row.predLabel" />
        </template>
      </el-table-column>
      <el-table-column label="异常分数" width="110">
        <template #default="{ row }">
          <span class="num">{{ row.predScore.toFixed(4) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="检测耗时" width="110">
        <template #default="{ row }">
          <span class="num">{{ (row.inferenceTime / 1000).toFixed(1) }} 秒</span>
        </template>
      </el-table-column>
      <el-table-column label="检测时间" width="170">
        <template #default="{ row }">
          <span class="num">{{ formatTime(row.detectedAt) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button link type="primary" @click.stop="$emit('row-click', row.recordId)">
            查看详情
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    <EmptyState
      v-if="!loading && records.length === 0"
      title="当前筛选条件下暂无检测记录"
      description="调整筛选条件或前往智能检测页上传图片"
    />
  </div>
</template>

<script setup lang="ts">
import type { RecordItem } from '@/types/api'
import GlowBadge from '@/components/GlowBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

defineProps<{
  records: RecordItem[]
  loading?: boolean
}>()

const emit = defineEmits<{
  (e: 'row-click', recordId: string): void
  (e: 'selection-change', ids: string[]): void
}>()

function handleSelectionChange(rows: RecordItem[]) {
  emit('selection-change', rows.map((row) => row.recordId))
}

function formatTime(value: string) {
  return value.replace('T', ' ')
}
</script>

<style scoped lang="scss">
.category-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.experimental-tag {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  color: #e6a23c;
  border: 1px solid rgba(230, 162, 60, 0.5);
  background: rgba(230, 162, 60, 0.12);
}
</style>