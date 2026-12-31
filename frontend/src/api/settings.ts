import type { Category, SystemSettingsResponse } from '@/types/api'
import { http, unwrap } from './http'

export function getSettings(): Promise<SystemSettingsResponse> {
  return unwrap(http.get('/api/settings'))
}

export function updateThreshold(
  category: Category,
  anomalyThreshold: number,
): Promise<SystemSettingsResponse> {
  return unwrap(
    http.put('/api/settings/threshold', { category, anomalyThreshold }),
  )
}