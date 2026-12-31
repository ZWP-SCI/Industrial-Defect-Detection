<template>
  <div ref="chartRef" class="trend-chart"></div>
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
  const dates = props.data.dailyTrend.map((item) => item.date.slice(5))
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { top: 0, right: 0, data: ['正常', '异常'] },
    grid: { left: 40, right: 16, top: 36, bottom: 28 },
    xAxis: { type: 'category', data: dates, boundaryGap: false },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '正常',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        data: props.data.dailyTrend.map((item) => item.normal),
        lineStyle: { color: '#52E0C1', width: 2 },
        itemStyle: { color: '#52E0C1' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(82, 224, 193, 0.28)' },
            { offset: 1, color: 'rgba(82, 224, 193, 0)' },
          ]),
        },
      },
      {
        name: '异常',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        data: props.data.dailyTrend.map((item) => item.anomaly),
        lineStyle: { color: '#FF6B5B', width: 2 },
        itemStyle: { color: '#FF6B5B' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(255, 107, 91, 0.28)' },
            { offset: 1, color: 'rgba(255, 107, 91, 0)' },
          ]),
        },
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
.trend-chart {
  width: 100%;
  height: 260px;
}
</style>