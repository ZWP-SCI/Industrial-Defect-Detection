import type { Category, DetectionMode, DetectionResultResponse } from '@/types/api'
import { httpLong, unwrap } from './http'

export function detect(
  file: File,
  category: Category,
  detectionMode: DetectionMode = 'official',
): Promise<DetectionResultResponse> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('category', category)
  formData.append('detection_mode', detectionMode)
  return unwrap(httpLong.post('/api/detection/detect', formData))
}