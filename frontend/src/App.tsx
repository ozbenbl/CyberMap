import { apiUrl } from './api/config'
import { useEffect, useMemo, useState } from 'react'
import SyncStatusCard from './features/sync/SyncStatusCard'
import AdvancedThreats from './AdvancedThreats'

type CVE = { cve_id:string; vendor_project:string; product:string; vulnerability_name:string; short_description:string; required_action:string; date_added:string; due_date:string; ransomware_campaign_use:string|null; cwes:string[]; source:string }
type ApiResult = { total:number; items:CVE[] }
const api = async (url:string) => { const r=await fetch(apiUrl(url)); if(!r.ok) throw new Error('API yanıt vermedi'); return r.json() }
const date = (v:string) => new Date(v+'T12:00:00').toLocaleDateString('tr-TR')

export default function App() {
 const [activeSection,setActiveSection]=useState('overview'); const [query,setQuery]=useState(''); const [data,setData]=useState<ApiResult>({total:0,items:[]}); const [stats,setStats]=useState({total:0,added_last_30_days:0,known_ransomware:0}); const [loading,setLoading]=useState(true); const [error,setError]=useState(''); const [selected,setSelected]=useState<CVE|null>(null)
 useEffect(() => {
  setLoading(true)
  Promise.all([
    api('/api/vulnerabilities/stats'),
    api('/api/vulnerabilities?limit=250')
  ])
    .then(([statsResult, dataResult]) => {
      setStats(statsResult)
      setData(dataResult)
    })
    .catch(e => setError(e.message || 'API verileri alınamadı'))
    .finally(() => setLoading(false))
}, [])
 const filtered=useMemo(()=>data.items.filter(x=>[x.cve_id,x.vendor_project,x.product,x.vulnerability_name,x.short_description].join(' ').toLocaleLowerCase('tr').includes(query.toLocaleLowerCase('tr'))),[data,query])
 return <div className="app-shell" id="overview"><aside className="sidebar"><div className="brand"><span className="brand-icon"><img src="/cybermap-logo.jpeg" alt="CyberMap TR" /></span><div><b>CYBERMAP</b><small>THREAT INTELLIGENCE</small></div></div><nav>
<a href="#overview" className={activeSection === "overview" ? "active" : ""} onClick={() => setActiveSection("overview")}>▦　Genel Bakış</a>
<a href="#critical-feed" className={activeSection === "critical-feed" ? "active" : ""} onClick={() => setActiveSection("critical-feed")}>◈　Kritik Tehditler</a>
<a href="#cve-table" className={activeSection === "cve-table" ? "active" : ""} onClick={() => setActiveSection("cve-table")}>⌕　Zafiyetler (CVE)</a>
<a href="#threat-trends" className={activeSection === "threat-trends" ? "active" : ""} onClick={() => setActiveSection("threat-trends")}>◷　KEV Tehdit Analizleri</a>
<a href="#technology-risk" className={activeSection === "technology-risk" ? "active" : ""} onClick={() => setActiveSection("technology-risk")}>⌕　Teknoloji Risk Kontrolü</a>
<a href="#alert-archive" className={activeSection === "alert-archive" ? "active" : ""} onClick={() => setActiveSection("alert-archive")}>▤　Alarm Arşivi</a>
<a href="#security-report" className={activeSection === "security-report" ? "active" : ""} onClick={() => setActiveSection("security-report")}>⇩　Güvenlik Raporu</a>
</nav><div className="sidebar-bottom"><span className="live-dot"/> CISA KEV canlı veri bağlantısı<small>GLOBAL CYBERSECURITY</small></div></aside>
 <main className="main"><header className="topbar"><div><span className="eyebrow">GLOBAL SİBER TEHDİT İSTİHBARATI</span><h1>Güvenlik Operasyonları <span>Paneli</span></h1></div><div className="top-right"><span className="live-pill"><i/> LIVE DATA</span><button className="theme-toggle" onClick={() => { const next = document.documentElement.dataset.theme === "light" ? "dark" : "light"; document.documentElement.dataset.theme = next; localStorage.setItem("cybermap-theme", next); }} title="Açık / Koyu Tema">{document.documentElement.dataset.theme === "light" ? "☀" : "☾"}</button></div></header>
 <section className="welcome"><div><h2>Tehdit görünürlüğü. <strong>Proaktif savunma.</strong></h2><p>CISA Known Exploited Vulnerabilities kataloğundan alınan güncel zafiyet verileri.</p></div></section>
 <div className="stats-grid"><article className="stat" role="button" tabIndex={0} onClick={() => document.getElementById("cve-table")?.scrollIntoView({ behavior: "smooth" })} onKeyDown={e => e.key === "Enter" && document.getElementById("cve-table")?.scrollIntoView({ behavior: "smooth" })}><label>KEV KATALOĞU</label><strong>{stats.total.toLocaleString('tr-TR')||data.total.toLocaleString('tr-TR')}</strong><span>Bilinen istismar edilen açık</span><b className="stat-icon">⌁</b></article><article className="stat" role="button" tabIndex={0} onClick={() => document.getElementById("cve-table")?.scrollIntoView({ behavior: "smooth" })}><label>SON 30 GÜNDE EKLENEN</label><strong>{stats.added_last_30_days}</strong><span>Yeni zafiyet kaydı</span><b className="stat-icon orange">↗</b></article><article className="stat" role="button" tabIndex={0} onClick={() => document.getElementById("critical-feed")?.scrollIntoView({ behavior: "smooth" })}><label>RANSOMWARE İLİŞKİLİ</label><strong>{stats.known_ransomware}</strong><span>Fidye yazılımı kullanım kaydı</span><b className="stat-icon red">!</b></article><article className="stat" role="button" tabIndex={0} onClick={() => document.getElementById("source-health")?.scrollIntoView({ behavior: "smooth" })}><label>VERİ KAYNAĞI</label><strong className="source-value">CISA <span>KEV</span></strong><span>Resmî katalog • senkronize</span><b className="stat-icon green">✓</b></article></div>
 <section className="map-dashboard"><div className="map-side panel" id="critical-feed"><span className="eyebrow">CRITICAL THREAT FEED</span><h3>Kritik Tehditler</h3><p>Aktif istismar edilen zafiyetlere hızlı erişim</p><div className="critical-list">{data.items.filter(x=>x.ransomware_campaign_use==='Known').slice(0,4).map(x=><div key={x.cve_id}><b>{x.cve_id}</b><span>{x.vulnerability_name||x.product}</span><em>RANSOMWARE</em></div>)}{data.items.filter(x=>x.ransomware_campaign_use==='Known').length===0&&<div className="critical-empty">Ransomware ilişkili kayıt bulunamadı.</div>}</div></div></section>
 

<div className="content-grid"><section className="panel" id="cve-table"><div className="panel-head"><div><span className="eyebrow">THREAT FEED</span><h3>Bilinen İstismar Edilen Zafiyetler</h3></div><span className="count">{filtered.length} / {data.total} kayıt</span></div><div className="search-row"><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="CVE, üretici, ürün veya anahtar kelime ara…"/><span>⌕</span></div>{error&&<p className="error">{error}. Backend çalışıyor mu kontrol edin.</p>}{loading?<div className="empty">Zafiyet verileri yükleniyor…</div>:<div className="table-wrap"><table><thead><tr><th>CVE KİMLİĞİ</th><th>ZAFİYET / ÜRÜN</th><th>EKLENME</th><th>SON TARİH</th><th>RANSOMWARE</th></tr></thead><tbody>{filtered.slice(0,100).map(x=><tr key={x.cve_id} onClick={()=>setSelected(x)}><td><b className="cve">{x.cve_id}</b><small>{x.vendor_project}</small></td><td><strong>{x.vulnerability_name||x.product}</strong><small>{x.product} · {x.short_description}</small></td><td>{date(x.date_added)}</td><td><span className="due">{date(x.due_date)}</span></td><td><span className={x.ransomware_campaign_use==='Known'?'tag danger':'tag'}>{x.ransomware_campaign_use==='Known'?'KNOWN':'—'}</span></td></tr>)}</tbody></table>{filtered.length===0&&<div className="empty">Aramanızla eşleşen kayıt yok.</div>}</div>}</section><aside className="right-column"><section className="panel mini-panel" id="source-health"><span className="eyebrow">SOURCE HEALTH</span><h3>Veri Kaynağı Durumu</h3><SyncStatusCard/></section><section className="panel mini-panel"><span className="eyebrow">RİSK BİLGİSİ</span><h3>KEV neden önemli?</h3><p>CISA KEV kataloğu, gerçek dünyada aktif olarak istismar edildiği bilinen güvenlik açıklarını listeler. Kurumlar için öncelikli yama ve risk azaltma kaynağıdır.</p><a href="https://www.cisa.gov/known-exploited-vulnerabilities-catalog" target="_blank" rel="noreferrer">Resmî kataloğu görüntüle ↗</a></section></aside></div>
 <AdvancedThreats />
  <footer>CYBERMAP <span>Veri kaynağı: CISA KEV • Bu panel güvenlik farkındalığı ve önceliklendirme amacıyla hazırlanmıştır.</span></footer>
 {selected&&<div className="modal-backdrop" onClick={()=>setSelected(null)}><article className="modal" onClick={e=>e.stopPropagation()}><button className="close" onClick={()=>setSelected(null)}>×</button><span className="eyebrow">CVE DETAYI</span><h2>{selected.cve_id}</h2><h3>{selected.vulnerability_name}</h3><p>{selected.short_description}</p><dl><dt>Üretici / Proje</dt><dd>{selected.vendor_project}</dd><dt>Ürün</dt><dd>{selected.product}</dd><dt>Yama son tarihi</dt><dd>{date(selected.due_date)}</dd><dt>Önerilen aksiyon</dt><dd>{selected.required_action}</dd><dt>CWE</dt><dd>{selected.cwes.join(', ')||'Belirtilmemiş'}</dd></dl></article></div>}
 </main></div>
}
