import { apiUrl } from './api/config'

import { useEffect, useMemo, useState } from 'react'

type CVE = {
  cve_id: string
  vendor_project: string
  product: string
  vulnerability_name: string
  date_added: string
  ransomware_campaign_use: string | null
  source: string
}

type Stats = {
  total: number
  known_ransomware: number
  added_last_30_days: number
}

type Trend = {
  daily: { date: string; kev: number; ransomware: number }[]
  last_7: { total: number; ransomware: number }
  last_30: { total: number; ransomware: number }
  last_90: { total: number; ransomware: number }
}

const dateText = (d: string) =>
  new Date(d + 'T12:00:00').toLocaleDateString('tr-TR')

export default function AdvancedThreats() {
  const [trend, setTrend] = useState<Trend | null>(null)
  const [stats, setStats] = useState<Stats>({ total: 0, known_ransomware: 0, added_last_30_days: 0 })
  const [items, setItems] = useState<CVE[]>([])
  const [tech, setTech] = useState('')
  const [archiveQuery, setArchiveQuery] = useState('')
  const [period, setPeriod] = useState('30')
  const [ransomwareOnly, setRansomwareOnly] = useState(false)

  useEffect(() => {
    Promise.all([
      fetch(apiUrl('/api/vulnerabilities/trends')).then(r => r.json()),
      fetch(apiUrl('/api/vulnerabilities?limit=500')).then(r => r.json()),
      fetch(apiUrl('/api/vulnerabilities/stats')).then(r => r.json())
    ]).then(([t, d, st]) => {
      setTrend(t)
      setItems(d.items || [])
      setStats(st)
    })
  }, [])

  const techItems = items.filter(x =>
    [x.vendor_project, x.product, x.vulnerability_name]
      .join(' ').toLowerCase()
      .includes(tech.toLowerCase())
  )

  const since = new Date()
  since.setDate(since.getDate() - Number(period))

  const archive = items.filter(x => {
    const matches = [x.cve_id, x.vendor_project, x.product, x.vulnerability_name]
      .join(' ').toLowerCase().includes(archiveQuery.toLowerCase())

    return matches &&
      new Date(x.date_added) >= since &&
      (!ransomwareOnly || x.ransomware_campaign_use === 'Known')
  })

  const max = Math.max(1, ...(trend?.daily || []).map(x => x.kev))
  const vendorDistribution: [string, number][] = useMemo(() => {
    const counts = new Map<string, number>()
    items.forEach(x => {
      const vendor = (x.vendor_project || 'Bilinmeyen').trim()
      counts.set(vendor, (counts.get(vendor) || 0) + 1)
    })
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
  }, [items])

  const vendorMax = Math.max(1, ...vendorDistribution.map(x => x[1]))

  const productDistribution: [string, number][] = useMemo(() => {
    const counts = new Map<string, number>()
    items.forEach(x => {
      const product = (x.product || 'Bilinmeyen').trim()
      counts.set(product, (counts.get(product) || 0) + 1)
    })
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
  }, [items])

  const productMax = Math.max(1, ...productDistribution.map(x => x[1]))



  return <div className="advanced-threats">

    <section className="panel analytics-panel" id="threat-trends">
      <div className="panel-head">
        <div>
          <span className="eyebrow">THREAT ANALYSIS</span>
          <h3>KEV Tehdit Analizleri</h3>
        </div>
        <span className="live-pill">CISA KEV</span>
      </div>
<div className="analytics-grid">
    <div className="analytics-card">
      <span>Toplam KEV Kaydı</span>
      <strong>{stats.total.toLocaleString('tr-TR')}</strong>
      <small>Aktif istismar edildiği bilinen zafiyetler</small>
    </div>
    <div className="analytics-card ransomware-card">
      <span>Ransomware İlişkili</span>
      <strong>{stats.known_ransomware.toLocaleString('tr-TR')}</strong>
      <small>Fidye yazılımı kullanım kaydı</small>
    </div>
    <div className="analytics-card ratio-card">
      <span>Ransomware Oranı</span>
      <strong>{stats.total ? ((stats.known_ransomware / stats.total) * 100).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) + '%' : '—'}</strong>
      <div className="ratio-track">
        <div style={{ width: `${Math.min(100, (stats.known_ransomware / (stats.total || 1)) * 100)}%` }} />
      </div>
      <small>Toplam katalog içindeki oran</small>
    </div>
  </div>




      <div className="analytics-grid">
        {[7, 30, 90].map(n => {
          const d = trend?.[`last_${n}` as keyof Trend] as
            { total: number; ransomware: number } | undefined

          return <div className="analytics-card" key={n}>
            <span>Son {n} Gün</span>
            <strong>{d?.total ?? '—'}</strong>
            <small>Eklenen KEV kayıtları</small>
            <small>Ransomware: {d?.ransomware ?? '—'}</small>
          </div>
        })}
      </div>

      <div style={{display:'flex',alignItems:'end',gap:4,height:130,overflow:'hidden',marginTop:20}}>
        {(trend?.daily || []).map(x =>
          <div key={x.date} title={`${x.date}: ${x.kev} kayıt`}
            style={{
              flex:1,
              minWidth:2,
              height:`${Math.max(3,x.kev/max*100)}%`,
              background:'#9B0C43',
              borderRadius:'3px 3px 0 0'
            }} />
        )}
      </div>
      <small>Günlük eklenen zafiyet kayıtları • Son 90 gün</small>
      <div className="analytics-card" style={{marginTop:20}}>
        <span>Üretici Bazında Zafiyet Dağılımı</span>
        <small>Mevcut KEV kataloğunda en çok kaydı bulunan 5 üretici</small>
        <div style={{display:'grid',gap:14,marginTop:18}}>
          {vendorDistribution.map(([vendor,count]) => (
            <div key={vendor}>
              <div style={{display:'flex',justifyContent:'space-between',gap:12,marginBottom:6}}>
                <strong style={{fontSize:13}}>{vendor}</strong>
                <span>{count} kayıt</span>
              </div>
              <div style={{height:9,background:'#2b1a2b',borderRadius:8,overflow:'hidden'}}>
                <div style={{width:`${count/vendorMax*100}%`,height:'100%',background:'#9B0C43',borderRadius:8}} />
              </div>
            </div>
          ))}
        </div>
      </div>



      <div className="analytics-card" style={{marginTop:20}}>
        <span>Ürün Bazında Zafiyet Dağılımı</span>
        <small>Mevcut KEV kataloğunda en çok kaydı bulunan 5 ürün</small>
        <div style={{display:'grid',gap:14,marginTop:18}}>
          {productDistribution.map(([product,count]) => (
            <div key={product}>
              <div style={{display:'flex',justifyContent:'space-between',gap:12,marginBottom:6}}>
                <strong style={{fontSize:13}}>{product}</strong>
                <span>{count} kayıt</span>
              </div>
              <div style={{height:9,background:'#2b1a2b',borderRadius:8,overflow:'hidden'}}>
                <div style={{width:`${count/productMax*100}%`,height:'100%',background:'#C34B79',borderRadius:8}} />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="analytics-note">
        CISA KEV verileri, aktif istismar edildiği bilinen güvenlik açıklarını gösterir.
        Bu grafik saldırı sayısını değil, katalog kayıtlarının eklenme trendini gösterir.
      </div>
    </section>

    <section className="panel analytics-panel" id="technology-risk">
      <div className="panel-head">
        <div>
          <span className="eyebrow">TECHNOLOGY RISK</span>
          <h3>Teknoloji Risk Kontrolü</h3>
        </div>
      </div>

      <input
        className="search-row"
        style={{width:'100%',padding:14,background:'#170d22',color:'white',border:'1px solid #512544',borderRadius:10}}
        value={tech}
        onChange={e=>setTech(e.target.value)}
        placeholder="Windows Server, WordPress, Apache, PostgreSQL veya ürün ara..."
      />

      {tech && <div className="table-wrap">
        <table>
          <thead><tr><th>CVE</th><th>Üretici / Ürün</th><th>Zafiyet</th><th>Tarih</th></tr></thead>
          <tbody>
            {techItems.slice(0,50).map(x=>
              <tr key={x.cve_id}>
                <td><b className="cve">{x.cve_id}</b></td>
                <td>{x.vendor_project} / {x.product}</td>
                <td>{x.vulnerability_name}</td>
                <td>{dateText(x.date_added)}</td>
              </tr>
            )}
          </tbody>
        </table>
        {techItems.length===0 && <div className="empty">Eşleşen kayıt bulunamadı.</div>}
      </div>}
    </section>

    <section className="panel analytics-panel" id="alert-archive">
      <div className="panel-head">
        <div>
          <span className="eyebrow">ALERT ARCHIVE</span>
          <h3>Geçmiş Alarm Arşivi</h3>
        </div>
        <span className="count">{archive.length} kayıt</span>
      </div>

      <div style={{display:'flex',gap:10,flexWrap:'wrap',marginBottom:16}}>
        <input
          style={{flex:1,minWidth:200,padding:12,background:'#170d22',color:'white',border:'1px solid #512544',borderRadius:8}}
          value={archiveQuery}
          onChange={e=>setArchiveQuery(e.target.value)}
          placeholder="CVE, üretici veya ürün ara..."
        />
        <select value={period} onChange={e=>setPeriod(e.target.value)}
          style={{padding:12,background:'#170d22',color:'white',borderRadius:8}}>
          <option value="7">Son 7 gün</option>
          <option value="30">Son 30 gün</option>
          <option value="90">Son 90 gün</option>
          <option value="365">Son 1 yıl</option>
        </select>
        <label style={{display:'flex',alignItems:'center',gap:8}}>
          <input type="checkbox" checked={ransomwareOnly}
            onChange={e=>setRansomwareOnly(e.target.checked)}/>
          Ransomware
        </label>
      </div>

      <div className="table-wrap">
        <table>
          <thead><tr><th>CVE</th><th>Ürün</th><th>Eklenme</th><th>Kaynak</th><th>Alarm</th></tr></thead>
          <tbody>
            {archive.slice(0,100).map(x=>
              <tr key={x.cve_id}>
                <td><b className="cve">{x.cve_id}</b></td>
                <td>{x.vendor_project} / {x.product}</td>
                <td>{dateText(x.date_added)}</td>
                <td>{x.source || 'CISA KEV'}</td>
                <td>{x.ransomware_campaign_use==='Known'?'RANSOMWARE':'KEV'}</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="analytics-note">
        Bu arşiv mevcut katalogdaki kayıtları tarihe göre filtreler.
        Geçmiş senkronizasyonların tam alarm geçmişi ayrıca saklanmadığından,
        silinmiş veya katalogdan çıkarılmış kayıtları içermez.
      </div>
    </section>

    <section className="panel analytics-panel" id="security-report">
      <div className="panel-head">
        <div>
          <span className="eyebrow">SECURITY REPORT</span>
          <h3>Otomatik Güvenlik Raporu</h3>
        </div>
        <span className="live-pill">SON 30 GÜN</span>
      </div>

      <p>Son 30 gün içinde eklenen KEV kayıtlarını, ransomware ilişkili açıkları
        ve katalog trendlerini rapor olarak görüntüleyebilir veya PDF kaydedebilirsin.</p>

      <button className="active" onClick={()=>window.print()}
        style={{padding:'12px 20px',borderRadius:8,cursor:'pointer'}}>
        Raporu görüntüle / PDF olarak kaydet
      </button>
    </section>
  </div>
}
