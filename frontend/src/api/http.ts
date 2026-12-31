import axios, { type AxiosError, type AxiosInstance } from 'axios'
import { ElMessage } from 'element-plus'
import type { ApiResponse } from '@/types/api'

const DEFAULT_TIMEOUT = 10000
const DETECT_TIMEOUT = 60000

function createClient(timeout: number): AxiosInstance {
  const client = axios.create({ timeout })
  client.interceptors.response.use(
    (response) => {
      const body = response.data as ApiResponse<unknown>
      if (body.code === 0) {
        return response
      }
      ElMessage.error(body.message || '请求失败')
      return Promise.reject(new Error(body.message))
    },
    (error: AxiosError) => {
      if (error.code === 'ECONNABORTED') {
        ElMessage.error('请求超时，请重试')
      } else if (!error.response) {
        ElMessage.error('无法连接后端服务，请确认服务已启动')
      } else {
        const body = error.response.data as ApiResponse<unknown> | undefined
        ElMessage.error(body?.message || '请求失败')
      }
      return Promise.reject(error)
    },
  )
  return client
}

export const http = createClient(DEFAULT_TIMEOUT)
export const httpLong = createClient(DETECT_TIMEOUT)

export async function unwrap<T>(
  promise: Promise<{ data: ApiResponse<T> }>,
): Promise<T> {
  const response = await promise
  return response.data.data as T
}