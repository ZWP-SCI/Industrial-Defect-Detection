<template>
  <div ref="chartRef" class="confusion-chart"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'

const props = defineProps<{ matrix: number[][] }>()

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

const LABELS = [
  ['TN', 'FP'],
  ['FN', 'TP'],
]

function render() {
  if (!chart) return
  const data: { name: string; value: number; x: number; y: number }[] = []
  let max = 1
  for (let i = 0; i < 2; i++) {
    for (let j = 0; j < 2; j++) {
      const value = props.matrix[i][j]
      max = Math.max(max, value)
      data.push({ name: LABELS[i][j], value, x: j, y: i })
    }
  }

  chart.setOption({
    tooltip: { trigger: 'item' },
    grid: { left: 90, right: 40, top: 30, bottom: 60 },
    xAxis: {
      type: 'category',
      data: ['预测正常', '预测异常'],
    },
    yAxis: {
      type: 'category',
      data: ['实际正常', '实际异常'],
    },
    visualMap: {
      min: 0,
      max,
      calculable: false,
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      show: false,
    },
    series: [
      {
        type: 'heatmap',
        data: data.map((item) => [item.x, item.y, item.value]),
        label: {
          show: true,
          fontSize: 16,
          fontWeight: 700,
          color: '#E8ECF4',
          formatter: (params: { data: [number, number, number] }) => {
            const [x, y] = [params.data[0], params.data[1]]
            return `${LABELS[y][x]}\n${params.data[2]}`
          },
        },
        itemStyle: {
          borderColor: '#1E2330',
          borderWidth: 2,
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
.confusion-chart {
  width: 100%;
  height: 300px;
}
</style>