import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { DetectionResultResponse } from '@/types/api'

export const useDetectionStore = defineStore('detection', () => {
  const lastResult = ref<DetectionResultResponse | null>(null)

  function setResult(result: DetectionResultResponse) {
    lastResult.value = result
  }

  function clear() {
    lastResult.value = null
  }

  return { lastResult, setResult, clear }
})