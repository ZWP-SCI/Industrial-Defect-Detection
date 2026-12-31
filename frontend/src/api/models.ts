import type { ModelListResponse } from '@/types/api'
import { http, unwrap } from './http'

export function getModels(): Promise<ModelListResponse> {
  return unwrap(http.get('/api/models'))
}