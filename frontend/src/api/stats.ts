import type { CategoryFilter, StatsOverviewResponse } from '@/types/api'
import { http, unwrap } from './http'

export function getStatsOverview(
  category: CategoryFilter = 'all',
): Promise<StatsOverviewResponse> {
  return unwrap(http.get('/api/stats/overview', { params: { category } }))
}