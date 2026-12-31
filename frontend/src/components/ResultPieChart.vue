<template>
  <div ref="chartRef" class="pie-chart"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { StatsOverviewResponse } from '@/types/api'

const props = defineProps<{ data: StatsOverviewResponse }>()

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

function render() {
  if (!chart) return
  chart.setOption({
    title: {
      text: String(props.data.totalCount),
      subtext: '检测总数',
      left: 'center',
      top: '40%',
      textStyle: { color: '#E8ECF4', fontSize: 28, fontWeight: 700 },
      subtextStyle: { color: '#8A93A6', fontSize: 12 },
    },
    tooltip: { trigger: 'item' },
    series: [
      {
        type: 'pie',
        radius: ['52%', '72%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderColor: '#1E2330',
          borderWidth: 2,
        },
        label: { show: false },
        data: [
          {
            name: '正常',
            value: props.data.normalCount,
            itemStyle: { color: '#52E0C1' },
          },
          {
            name: '异常',
            value: props.data.anomalyCount,
            itemStyle: { color: '#FF6B5B' },
          },
        ],
      },
    ],
  })
}

function handleResize() {
  chart?.resize()
}

onMounted(() => {
  chart = echarts.init(chartRef.value!, 'industrial-dark')
  render()
  window.addEventListener('resize', handleResize)
})

watch(() => props.data, render)

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
  chart = null
})
</script>

<style scoped lang="scss">
.pie-chart {
  width: 100%;
  height: 260px;
}
</style>