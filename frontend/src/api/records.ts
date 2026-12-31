import type {
  RecordDetailResponse,
  RecordPageResponse,
  RecordQueryParams,
} from '@/types/api'
import { http, unwrap } from './http'

export function getRecords(
  params: RecordQueryParams,
): Promise<RecordPageResponse> {
  return unwrap(http.get('/api/records', { params }))
}

export function getRecordDetail(
  recordId: string,
): Promise<RecordDetailResponse> {
  return unwrap(http.get(`/api/records/${recordId}`))
}