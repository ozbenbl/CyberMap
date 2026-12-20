import axios from 'axios'
import { apiUrl } from './config'

export interface SourceStatus {
  last_success_at: string | null
  source: 'cisa' | 'github' | null
  source_url: string | null
  catalog_version: string | null
  date_released: string | null
  record_count: number
  last_attempt_at: string | null
  last_attempt_ok: boolean | null
  stale: boolean
  interval_minutes: number
}

export async function getSourceStatus(): Promise<SourceStatus> {
  const response = await axios.get<SourceStatus>(apiUrl('/api/sources/status'), { timeout: 10_000 })
  return response.data
}
