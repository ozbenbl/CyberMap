# Kurulum ve aşama aşama test (macOS)

Gerekenler: **Python 3.12** (macOS'un hazır 3.9 sürümü yetmez), Node 22+, Docker Desktop.
Tüm komutlar proje kök klasöründen başlar.

## Hazırlık
```bash
cp .env.example .env        # üç yerdeki "degistirin" yerine aynı parolayı yazın (yalnız harf/rakam)
docker compose up -d db     # PostgreSQL; cybermap ve cybermap_test veritabanları
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export TEST_DATABASE_URL=postgresql+psycopg://cybermap:PAROLANIZ@localhost:5432/cybermap_test
```
Aşağıdaki komutlar `backend/` içinde, sanal ortam açıkken çalıştırılır.

## 1. Veritabanı
```bash
alembic upgrade head && alembic check
```
Beklenen: `No new upgrade operations detected.`

## 2. Kaynak istemcisi ve doğrulama
```bash
pytest tests/test_kev_client.py -q        # 6 test
```

## 3. Güvenli kayıt ve güncelleme
```bash
pytest tests/test_sync.py -q              # 22 test
```
Mükerrer kayıt, 304, aynı sürümde değişen içerik, aynaya geçiş, eski veya
küçülmüş dosyanın reddi, bozuk dosyada ve veritabanı hatasında geri alma.

## 4. Otomatik senkronizasyon ve loglama
```bash
python -m app.worker --once    # beklenen: durum=updated yeni=<katalog sayısı>
python -m app.worker --once    # beklenen: durum=unchanged yeni=0
docker compose exec db psql -U cybermap -d cybermap -c \
  "select source,status,http_status,records_added,records_updated from sync_logs order by id"
docker compose exec db psql -U cybermap -d cybermap -c \
  "select count(*), count(distinct cve_id) from vulnerabilities"   # iki sayı eşit olmalı
```
Sürekli çalıştırma: `python -m app.worker` (durdurmak için Ctrl+C).

## 5. Durum API'si
```bash
pytest tests/test_api.py -q               # 4 test
uvicorn app.main:app --port 8000          # ayrı bir terminalde açık bırakın
curl -s http://localhost:8000/api/sources/status
```

## 6. Arayüz
```bash
cd ../frontend
npm ci
npm test && npm run build
npm run dev                               # http://localhost:5173
```
Kesinti denemesi: API'yi durdurun; kart en geç 60 saniyede "Sunucuya ulaşılamıyor"
demeli ve son bilgileri korumalı.

## Her şeyi Docker ile çalıştırma
```bash
docker compose up --build
```
Bu adım teslimden önce **denenmedi** (geliştirme ortamında Docker servisi yoktu).

## Davranış notları
- Kaynak sırası: CISA, olmazsa resmî GitHub aynası. İkisi de olmazsa veri korunur.
- Günde en az bir kez koşulsuz tam indirme yapılır.
- Son uygulanandan eski `dateReleased` taşıyan dosya reddedilir.
- Katalog bir seferde %10'dan fazla küçülürse dosya reddedilir. CISA gerçekten
  büyük bir temizlik yaparsa `app/services/sync.py` içindeki `MIN_KEPT_RATIO` değiştirilmelidir.
- Katalogdan çıkan kayıt silinmez, `removed_at` ile işaretlenir.
- Loglar standart çıktıya yazılır; her deneme ayrıca `sync_logs` tablosundadır.

## Henüz yapılmayanlar
Kimlik doğrulama, `/api/sync/logs`, alarm ve WebSocket, risk skoru, NVD, harita, dashboard.

`test_kev_sources.py` bağımsız kalır: kendi kopyanızı `tools/` klasörüne koyabilirsiniz;
uygulama onu içe aktarmaz.
