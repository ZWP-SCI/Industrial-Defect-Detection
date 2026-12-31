<template>
  <div ref="chartRef" class="classification-chart"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import type { ModelMetricsResponse } from '@/types/api'

const props = defineProps<{ metrics: ModelMetricsResponse }>()

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

interface MetricEntry {
  name: string
  value: number | null
}

const entries: MetricEntry[] = [
  { name: 'Accuracy', value: props.metrics.accuracy },
  { name: 'Precision', value: props.metrics.precision },
  { name: 'Recall', value: props.metrics.recall },
  { name: 'F1', value: props.metrics.f1 },
  { name: 'Image AUROC', value: props.metrics.imageAuroc },
  { name: 'IoU', value: props.metrics.iou },
]

function render() {
  if (!chart) return
  const available = entries.filter((item) => item.value !== null)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 16, top: 20, bottom: 40 },
    xAxis: {
      type: 'category',
      data: available.map((item) => item.name),
      axisLabel: { interval: 0, rotate: 20 },
    },
    yAxis: { type: 'value', min: 0, max: 1 },
    series: [
      {
        type: 'bar',
        barWidth: '42%',
        data: available.map((item) => item.value as number),
        itemStyle: {
          borderRadius: [4, 4, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#36CFC9' },
            { offset: 1, color: '#5B8FF9' },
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

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
  chart = null
})
</script>

<style scoped lang="scss">
.classification-chart {
  width: 100%;
  height: 300px;
}
</style>