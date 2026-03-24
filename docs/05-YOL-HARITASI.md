# Proje Yol Haritasi: MVP'den Uretime

## Buyuk Resim

```
 FAZ 1          FAZ 2            FAZ 3           FAZ 4           FAZ 5
 MVP            Veri             Akil            Arayuz          Otomasyon
 ──────────►──────────────►──────────────►──────────────►──────────────►

 Temel altyapi   Gercek veri     Skorlama &      Dashboard &     Otomatik
 + 1 kaynak      kaynaklari      AI raporlama    Telegram Bot    izleme
 calissin        cogalsin        olgunlassin     kullanilsin     calissin
```

---

## FAZ 1 — MVP (Temel Iskelet)

**Hedef:** Tek bir urunu, tek bir kaynaktan tarayip basit bir skor uretmek.
Uctan uca calisan en kucuk sistem.

### Adim 1.1 — Proje Kurulumu
- Python proje yapisi olustur
- claude-agent-sdk kurulumu
- SQLite veritabani + schema.sql
- Config dosyasi (API key yonetimi)
- Git repo init

### Adim 1.2 — Ilk MCP Sunucusu: database-mcp
- SQLite baglantisi
- save_product tool
- save_market_snapshot tool
- query_data tool (read-only)
- Test: Urun kaydet & oku

### Adim 1.3 — Ilk Veri Kaynagi: Google Trends
- pytrends kutuphanesi entegrasyonu
- google-trends-mcp sunucusu
  - get_trend tool
  - rising_queries tool
- Test: "bamboo toothbrush" + "DE" → trend verisi

### Adim 1.4 — Ilk Subagent: product-scanner
- Agent SDK ile subagent tanimi
- WebSearch + WebFetch ile basit veri toplama
- Trend verisini database'e kaydet
- Test: Urun adi gir → trend verisi DB'de

### Adim 1.5 — Basit Skorlama
- Sadece trend_score hesapla (1-10)
- opportunity_scorer.py (basitlestirilmis)
- Test: Skor hesapla & DB'ye yaz

### Adim 1.6 — Orkestrator
- main.py: query() ile ana ajan
- "arastir [urun]" komutunu isle
- scanner → scorer akisi
- Test: Terminal'den uctan uca calistir

### MVP Ciktisi
```
$ python main.py "bambu dis fircasi arastir"

Urun: Bambu Dis Fircasi
Google Trends (DE): 72/100, Yukseliyor
Google Trends (US): 45/100, Stabil
Google Trends (UK): 58/100, Yukseliyor
Trend Skoru: DE=8.2, UK=7.1, US=5.5
```

---

## FAZ 2 — Veri Zenginlestirme

**Hedef:** Gercek marketplace verisi toplamak. Birden fazla kaynaktan
fiyat, satici, rekabet verisi.

### Adim 2.1 — Playwright MCP Entegrasyonu
- @playwright/mcp kurulumu
- Tarayici otomasyon test
- Anti-bot korumasi stratejisi (rate limiting, delay)
- Test: Amazon.de'yi ac → urun ara → veri cek

### Adim 2.2 — marketplace-mcp: Amazon Modulu
- Amazon arama (ulke bazli: .de, .com, .co.uk, .fr)
- Fiyat, satici sayisi, review sayisi, BSR cekme
- search_amazon tool
- Veriyi normalize et (farkli para birimleri → USD)
- Test: 5 ulkede "bamboo toothbrush" ara

### Adim 2.3 — marketplace-mcp: AliExpress Modulu
- AliExpress arama
- Tedarik fiyati, MOQ, satici sayisi
- search_aliexpress tool
- Test: Tedarik fiyati cek & karsilastir

### Adim 2.4 — marketplace-mcp: eBay Modulu
- eBay Browse API entegrasyonu (resmi API)
- search_ebay tool
- Test: eBay verileri DB'de

### Adim 2.5 — Ulke Profilleri Seed Data
- country_profiles tablosunu doldur
- 15-20 hedef ulke verisi
  - GDP, nufus, e-ticaret penetrasyonu
  - Kargo maliyetleri (TR'den)
  - Gumruk oranlari, KDV
  - Dominant platformlar
- Veri kaynaklari: World Bank API, manual research

### Adim 2.6 — Veri Pipeline'i
- Tum kaynaklari sirayla calistir
- Hata yonetimi (kaynak erisilemezse devam et)
- Veri tutarlilik kontrolu
- Test: Tam tarama → DB'de tum tablolar dolu

### Faz 2 Ciktisi
```
Urun: Bambu Dis Fircasi
Tedarik: $0.25-0.60 (AliExpress, MOQ: 100)

Amazon DE: €4.99 avg, 120 satici, 342 review, BSR #1500
Amazon US: $5.99 avg, 450 satici, 890 review, BSR #3200
Amazon UK: £4.49 avg, 85 satici, 210 review, BSR #980
eBay US:   $4.50 avg, 200 listeleme
```

---

## FAZ 3 — Akil Katmani (Skorlama + AI Rapor)

**Hedef:** Ham veriyi anlamli ic goruye cevirmek.
Firsat skorlama + Claude ile akilli raporlama.

### Adim 3.1 — Tam Skorlama Algoritmasi
- opportunity_scorer.py (tam versiyon)
  - demand_score (trend + BSR + reviews)
  - competition_score (satici + yogunlasma)
  - profit_margin_score (maliyet hesabi)
  - trend_score (yon + momentum)
  - market_access_score (kargo + penetrasyon)
- Agirlik kalibrasyonu
- Guvenilirlik seviyesi hesabi
- Test: Bilinen urunlerle dogrulama

### Adim 3.2 — market-analyzer Subagent
- Ham veriyi oku → skor hesapla
- Ulkeleri sirala
- Karsilastirma matrisi olustur
- Firsatlari otomatik isaretle
- Test: 5 ulke x 1 urun → siralama

### Adim 3.3 — report-generator Subagent
- Claude ile dogal dil rapor olusturma
- Rapor sablonlari:
  - full_analysis (tam analiz)
  - quick_summary (hizli ozet)
  - comparison (karsilastirma)
  - niche_discovery (nis kesfil)
- Raporu DB'ye kaydet
- Test: Tam rapor olustur → oku

### Adim 3.4 — Nis Kesif Motoru
- Kategori bazli tarama
- "Dusuk rekabet + Yuksek talep" filtresi
- Rising trends otomatik tespit
- Claude ile nis degerlendirmesi
- Test: "Kisisel bakim" → 5 nis oneri

### Adim 3.5 — Urun Karsilastirma
- 2+ urunu yan yana karsilastir
- Radar chart verisi olustur
- "Hangisi daha iyi?" sorusuna cevap
- Test: "bambu dis fircasi vs elektrikli dis fircasi"

### Faz 3 Ciktisi
```
PAZAR ANALIZ RAPORU: Bambu Dis Fircasi

EN IYI 3 PAZAR:
1. Almanya (DE) — Skor: 8.2/10
   Talep: 8.5 | Rekabet: 7.2 | Kar: 8.8 | Trend: 9.0
   Neden: Avrupa'nin en buyuk eko-bilincli pazari.

2. Isvec (SE) — Skor: 7.8/10
   ...

ONERI: GUCLU FIRSAT — Almanya ile baslayin.
```

---

## FAZ 4 — Kullanici Arayuzu

**Hedef:** Sistemi terminal disina cikarmak.
Telegram bot + Web dashboard.

### Adim 4.1 — Telegram Bot
- python-telegram-bot kutuphanesi
- Komut sistemi:
  - /arastir [urun] — Tam analiz baslat
  - /trend [urun] — Sadece trend bilgisi
  - /karsilastir [urun1] vs [urun2]
  - /pazarlar [urun] — Ulke siralamasi
  - /izle [urun] — Watchlist'e ekle
  - /liste — Watchlist'i goster
  - /rapor [urun] — Son raporu getir
  - /nis [kategori] — Nis kesfi
- Inline butonlar (ulke sec, detay gor)
- Analiz durum bildirimi ("Taraniyor... %40")
- Test: Telegram'dan uctan uca

### Adim 4.2 — Mesaj Formatlama
- Telegram markdown formati
- Skor gorselleri (emoji bar chart)
- Tablo formati (ulke karsilastirma)
- PDF rapor export (opsiyonel)

### Adim 4.3 — Web Dashboard (Next.js)
- Proje yapisi: Next.js + Tailwind + shadcn/ui
- Sayfalar:
  - / — Ana sayfa (son analizler, hizli arama)
  - /product/[id] — Urun detay sayfasi
  - /compare — Karsilastirma araci
  - /discover — Nis kesif
  - /watchlist — Izleme listesi
- Grafikler: recharts veya chart.js
  - Trend cizgi grafik
  - Ulke radar chart
  - Fiyat dagilim histogram
  - Rekabet heat map
- Responsive (mobil uyumlu)

### Adim 4.4 — Backend API (FastAPI)
- REST API endpoints:
  - POST /api/analyze — Yeni analiz baslat
  - GET  /api/products — Urun listesi
  - GET  /api/products/{id} — Urun detay + skorlar
  - GET  /api/products/{id}/markets — Pazar verileri
  - GET  /api/products/{id}/trends — Trend gecmisi
  - POST /api/compare — Karsilastir
  - GET  /api/discover/{category} — Nis kesif
  - POST /api/watchlist — Watchlist'e ekle
  - GET  /api/reports/{id} — Rapor getir
- WebSocket: Analiz ilerleme durumu
- Auth: API key veya JWT
- Rate limiting

---

## FAZ 5 — Otomasyon & Olgunlastirma

**Hedef:** Sistemi "set & forget" yapiya kavusturmak.
Otomatik izleme, alarm, surekli ogrenme.

### Adim 5.1 — Watchlist & Otomatik Tarama
- Cron job: Gunluk watchlist taramasi
- Fiyat degisikligi tespiti
- Yeni rakip girisi tespiti
- Trend degisikligi tespiti
- Alarm bildirimleri (Telegram)

### Adim 5.2 — Haftalik Digest Raporu
- Her Pazartesi otomatik rapor
- Watchlist ozeti
- Yeni firsatlar
- Trend degisimleri
- Telegram'dan gonderim

### Adim 5.3 — Veri Kalitesi & Dogrulama
- Anomali tespiti (fiyat spike, veri eksikligi)
- Capraz dogrulama (kaynak 1 vs kaynak 2)
- Guvenilirlik skorunu iyilestir
- Eski veriyi temizle (6+ ay)

### Adim 5.4 — Skorlama Kalibrasyonu
- Gercek satis verileri ile karsilastir
- Agirliklari ayarla (A/B test)
- Ulke bazli agirlik ozellestirme
- Basarili/basarisiz tahmin analizi

### Adim 5.5 — Ileri Ozellikler
- Mevsimsellik analizi (Noel, yaz, okul donemi)
- Tedarikci guvenilirlik skoru
- Rakip takip (belirli saticilari izle)
- Fiyat optimizasyonu onerisi
- Coklu kullanici destegi
- Toplu urun analizi (CSV import)

### Adim 5.6 — Olcekleme
- SQLite → PostgreSQL gecisi
- Redis cache (sik sorgulanan veriler)
- Kuyruk sistemi (arka plan taramalari)
- Docker containerization
- Cloud deployment (Railway / Hetzner)

---

## Teknoloji Gereksinim Listesi

| Paket / Arac | Faz | Amac |
|---|---|---|
| claude-agent-sdk | 1 | Ana ajan altyapisi |
| pytrends | 1 | Google Trends verisi |
| sqlite3 (built-in) | 1 | Veritabani |
| mcp (Python SDK) | 1 | MCP sunucu gelistirme |
| @playwright/mcp | 2 | Tarayici otomasyon |
| httpx / aiohttp | 2 | API cagrilari |
| python-telegram-bot | 4 | Telegram bot |
| fastapi + uvicorn | 4 | Web API |
| next.js + tailwind | 4 | Web dashboard |
| recharts | 4 | Grafikler |
| apscheduler | 5 | Zamanlanmis gorevler |
| postgresql + asyncpg | 5 | Olcekli DB |
| redis | 5 | Cache |
| docker | 5 | Deployment |

---

## Risk Matrisi

| Risk | Etki | Olasilik | Cozum |
|------|------|----------|--------|
| Amazon bot korumasi | Yuksek | Yuksek | Rate limiting, proxy rotation, resmi API'ye gecis |
| Google Trends limiti | Orta | Orta | Gecikme ekle, cache kullan, alternatif kaynak |
| Veri tutarsizligi | Orta | Orta | Capraz dogrulama, guvenilirlik skoru |
| API maliyet artisi | Orta | Dusuk | Token optimizasyonu, cache, kucuk model kullan |
| Yanlis skor/oneri | Yuksek | Orta | Kalibrasyon, gercek veri dogrulamasi, disclaimer |
| Yasal sorunlar (scraping) | Yuksek | Dusuk | ToS uyumu, resmi API tercih, robots.txt saygisi |

---

## Maliyet Tahmini (Aylik)

| Kalem | MVP | Tam Sistem |
|-------|-----|-----------|
| Claude API | ~$10-30 | ~$50-150 |
| Proxy/VPN (scraping) | $0 | ~$20-50 |
| Sunucu (VPS) | $0 (lokal) | ~$10-20 |
| Domain + SSL | $0 | ~$1-2 |
| **Toplam** | **~$10-30** | **~$80-220** |
