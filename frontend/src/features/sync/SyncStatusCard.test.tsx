import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { getSourceStatus, type SourceStatus } from '../../api/sources'
import SyncStatusCard from './SyncStatusCard'

vi.mock('../../api/sources', () => ({ getSourceStatus: vi.fn() }))
afterEach(cleanup)

const status: SourceStatus = {
  last_success_at: '2026-12-14T03:30:00Z',
  source: 'github',
  source_url: 'https://example.test/kev.json',
  catalog_version: '2026.12.11',
  date_released: '2026-12-11T20:18:40Z',
  record_count: 1826,
  last_attempt_at: '2026-12-14T03:30:00Z',
  last_attempt_ok: true,
  stale: false,
  interval_minutes: 15,
}

function show(value: Partial<SourceStatus>) {
  vi.mocked(getSourceStatus).mockResolvedValue({ ...status, ...value })
  render(<SyncStatusCard />)
}

test('son başarılı zamanı İstanbul saatiyle ve kaynağı gösterir', async () => {
  show({})
  expect(await screen.findByText(/14 Ara 2026 06:30/)).toBeTruthy()
  expect(screen.getByText('GitHub (CISA resmî aynası)')).toBeTruthy()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('başarısız deneme ve bayat veri uyarısı', async () => {
  show({ last_attempt_ok: false, stale: true, source: 'cisa' })
  expect(await screen.findByText(/Son deneme başarısız/)).toBeTruthy()
  expect(screen.getByText('Veri güncel olmayabilir.')).toBeTruthy()
  expect(screen.getByText('CISA (resmî adres)')).toBeTruthy()
})

test('hiç senkron yoksa tarih uydurmaz', async () => {
  show({ last_success_at: null, source: null, last_attempt_ok: null })
  expect(await screen.findByText('Henüz senkronizasyon yapılmadı.')).toBeTruthy()
})

test('API kapalıysa hata gösterir', async () => {
  vi.mocked(getSourceStatus).mockRejectedValue(new Error('x'))
  render(<SyncStatusCard />)
  expect(await screen.findByText(/Sunucuya ulaşılamıyor/)).toBeTruthy()
})
