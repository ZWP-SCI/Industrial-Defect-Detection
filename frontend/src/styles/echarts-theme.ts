import { registerTheme } from 'echarts'

export const INDUSTRIAL_DARK = 'industrial-dark'

export function registerEchartsTheme() {
  registerTheme(INDUSTRIAL_DARK, {
    backgroundColor: 'transparent',
    color: ['#36CFC9', '#5B8FF9', '#52E0C1', '#FF6B5B'],
    textStyle: {
      color: '#8A93A6',
      fontFamily: 'Segoe UI, Microsoft YaHei, sans-serif',
    },
    title: {
      textStyle: {
        color: '#E8ECF4',
      },
      subtextStyle: {
        color: '#8A93A6',
      },
    },
    legend: {
      textStyle: {
        color: '#8A93A6',
      },
    },
    categoryAxis: {
      axisLine: {
        lineStyle: {
          color: '#2A3040',
        },
      },
      axisTick: {
        lineStyle: {
          color: '#2A3040',
        },
      },
      axisLabel: {
        color: '#8A93A6',
      },
      splitLine: {
        lineStyle: {
          color: '#252B3A',
        },
      },
    },
    valueAxis: {
      axisLine: {
        lineStyle: {
          color: '#2A3040',
        },
      },
      axisTick: {
        lineStyle: {
          color: '#2A3040',
        },
      },
      axisLabel: {
        color: '#8A93A6',
      },
      splitLine: {
        lineStyle: {
          color: '#252B3A',
        },
      },
    },
    tooltip: {
      backgroundColor: '#232939',
      borderColor: '#2A3040',
      textStyle: {
        color: '#E8ECF4',
      },
    },
  })
}