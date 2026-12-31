import type { Category, ModelMetricsResponse } from '@/types/api'
import { http, unwrap } from './http'

export function getModelMetrics(
  category: Category,
): Promise<ModelMetricsResponse> {
  return unwrap(http.get('/api/metrics/model', { params: { category } }))
}