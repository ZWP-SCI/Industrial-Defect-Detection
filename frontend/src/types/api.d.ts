export type Category = 'bottle' | 'capsule' | 'metal_nut'
export type CategoryFilter = 'all' | Category
export type DetectionMode = 'official' | 'experimental'

export interface ApiResponse<T> {
  code: number
  message: string
  data: T | null
}

export type PredLabel = '正常' | '异常'

export interface ArtifactUrls {
  originalImage: string
  anomalyHeatmap: string
  predMask: string
  maskOverlay: string
}

export interface DetectionResultResponse {
  recordId: string
  category: Category
  imageName: string
  predLabel: PredLabel
  predScore: number
  threshold: number
  inferenceTime: number
  detectedAt: string
  maskAreaRatio: number | null
  artifacts: ArtifactUrls
  detectionMode: DetectionMode
  modelVersion: string | null
  experimental: boolean
}

export interface RecordItem {
  recordId: string
  category: Category
  imageName: string
  predLabel: PredLabel
  predScore: number
  threshold: number
  inferenceTime: number
  detectedAt: string
  detectionMode: DetectionMode
}

export interface RecordPageResponse {
  total: number
  page: number
  pageSize: number
  records: RecordItem[]
}

export interface AnomalyMapStats {
  minValue: number
  maxValue: number
  meanValue: number
}

export interface RecordDetailResponse {
  recordId: string
  category: Category
  imageName: string
  predLabel: PredLabel
  predScore: number
  threshold: number
  inferenceTime: number
  detectedAt: string
  maskAreaRatio: number | null
  artifacts: ArtifactUrls
  anomalyMapStats: AnomalyMapStats | null
  detectionMode: DetectionMode
}

export interface DailyTrendItem {
  date: string
  total: number
  normal: number
  anomaly: number
}

export interface StatsOverviewResponse {
  totalCount: number
  normalCount: number
  anomalyCount: number
  dailyTrend: DailyTrendItem[]
  recentRecords: RecordItem[]
}

export interface ModelMetricsResponse {
  accuracy: number | null
  precision: number | null
  recall: number | null
  f1: number | null
  imageAuroc: number | null
  pixelAuroc: number | null
  iou: number | null
  confusionMatrix: number[][] | null
  evaluatedImageCount: number | null
  datasetScope: string
  pixelAurocScope: string
  missingIndicators: string[]
  experimental: boolean
  experimentalDescription: string | null
}

export interface CategorySettingsItem {
  name: Category
  status: string
  available: boolean
  threshold: number | null
  thresholdSource: string | null
  checkpointPath: string | null
  experimental: boolean
  experimentalReady: boolean
  modelVersion: string | null
  imageSize: number | null
}

export interface SystemSettingsResponse {
  modelName: string
  inferenceDevice: string
  maxUploadSizeMb: number
  categories: CategorySettingsItem[]
}

export interface ModelRegistryEntryResponse {
  name: Category
  status: string
  statusText: string
  available: boolean
  checkpointPath: string | null
  threshold: number | null
  thresholdSource: string | null
  hasMetricsReport: boolean
  updatedAt: string
  failureReason: string | null
  experimental: boolean
  experimentalReady: boolean
  modelVersion: string | null
  imageSize: number | null
  experimentDescription: string | null
  confirmedAt: string | null
}

export interface ModelListResponse {
  categories: ModelRegistryEntryResponse[]
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  databaseOk: boolean
  modelStates: Record<Category, string>
}

export interface RecordQueryParams {
  page: number
  pageSize: number
  label: 'all' | 'normal' | 'anomaly'
  category?: CategoryFilter
  startTime?: string
  endTime?: string
}