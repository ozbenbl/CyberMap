import { useEffect, useState } from 'react'

import { getSourceStatus, type SourceStatus } from '../../api/sources'

const REFRESH_MS = 60_000
const SOURCE_NAMES = {
  cisa: 'CISA (resmî adres)',
  github: 'GitHub (CISA resmî aynası)',
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat('tr-TR', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'Europe/Istanbul',
  }).format(new Date(value))
}

export default function SyncStatusCard() {
  const [status, setStatus] = useState<SourceStatus | null>(null)
  const [unreachable, setUnreachable] = useState(false)

  useEffect(() => {
    let active = true
    const load = () =>
      getSourceStatus()
        .then((data) => {
          if (!active) return
          setStatus(data)
          setUnreachable(false)
        })
        .catch(() => active && setUnreachable(true))
    load()
    const timer = setInterval(load, REFRESH_MS)
    return () => {
      active = false
      clearInterval(timer)
    }
  }, [])

  return (
    <section
      aria-label="Veri kaynağı durumu"
      className="rounded-xl border border-cyan-900 bg-slate-900 p-5 shadow-lg"
    >
      <h2 className="mb-3 text-lg font-medium">CISA KEV senkronizasyonu</h2>

      {unreachable && (
        <p role="alert" className="mb-3 text-red-400">
          Sunucuya ulaşılamıyor.{status && ' Aşağıdaki bilgiler son alınan yanıttır.'}
        </p>
      )}
      {!status && !unreachable && <p className="text-slate-400">Yükleniyor…</p>}

      {status && !status.last_success_at && (
        <p className="text-orange-400">
          {status.last_attempt_ok === false
            ? 'Henüz başarılı senkronizasyon yok; son deneme başarısız oldu.'
            : 'Henüz senkronizasyon yapılmadı.'}
        </p>
      )}

      {status?.last_success_at && status.source && (
        <>
          {status.last_attempt_ok === false && (
            <p role="alert" className="mb-3 text-orange-400">
              Son deneme başarısız oldu; son başarılı veri gösteriliyor.
            </p>
          )}
          {status.stale && (
            <p role="alert" className="mb-3 text-orange-400">
              Veri güncel olmayabilir.
            </p>
          )}
          <dl className="grid grid-cols-1 gap-x-4 gap-y-2 sm:grid-cols-2">
            <dt className="text-slate-400">Son başarılı senkronizasyon</dt>
            <dd>{formatTime(status.last_success_at)}</dd>
            <dt className="text-slate-400">Veri kaynağı</dt>
            <dd>
              <a className="text-cyan-300 underline" href={status.source_url ?? undefined}
                 target="_blank" rel="noreferrer">
                {SOURCE_NAMES[status.source]}
              </a>
            </dd>
            <dt className="text-slate-400">Katalog sürümü</dt>
            <dd>{status.catalog_version}</dd>
            <dt className="text-slate-400">Kayıt sayısı</dt>
            <dd>{status.record_count}</dd>
          </dl>
        </>
      )}
    </section>
  )
}
