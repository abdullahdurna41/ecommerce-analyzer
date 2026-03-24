# API Tasarimi

## Kullanici Komutlari (Telegram / Terminal)

| Komut | Islem | Subagent |
|-------|-------|----------|
| arastir [urun] | Tam analiz baslat | scanner → analyzer → reporter |
| trend [urun] | Sadece trend bilgisi | scanner (sadece trends) |
| karsilastir [urun1] vs [urun2] | Iki urunu karsilastir | scanner x2 → analyzer → reporter |
| pazarlar [urun] | Ulke siralamasi | analyzer |
| izle [urun] | Watchlist'e ekle | database-mcp |
| liste | Watchlist'i goster | database-mcp |
| rapor [urun] | Son raporu getir | database-mcp |
| nis [kategori] | Nis kesfi | scanner → analyzer → reporter |
| fiyat [urun] [ulke] | Anlik fiyat kontrolu | scanner (tek ulke) |

## REST API Endpoints (Faz 4)

### Analiz

```
POST /api/analyze
Body: { "product_name": "bambu dis fircasi", "countries": ["DE","US","UK"] }
Response: { "task_id": "abc123", "status": "processing" }

GET /api/analyze/{task_id}/status
Response: { "status": "processing", "progress": 65, "step": "marketplace_scan" }

GET /api/analyze/{task_id}/result
Response: { "product": {...}, "markets": [...], "scores": [...], "report": "..." }
```

### Urunler

```
GET /api/products
Query: ?status=active&category=kisisel_bakim&sort=last_scanned
Response: { "products": [...], "total": 42, "page": 1 }

GET /api/products/{id}
Response: {
    "product": {...},
    "latest_scores": [...],
    "best_market": { "country": "DE", "score": 8.2 }
}

GET /api/products/{id}/markets
Query: ?platform=amazon&min_score=5
Response: { "markets": [...] }

GET /api/products/{id}/trends
Query: ?period=12m&countries=DE,US,UK
Response: { "trends": { "DE": [...], "US": [...] } }

GET /api/products/{id}/history
Response: { "snapshots": [...] }  -- Zaman icerisindeki degisim
```

### Karsilastirma

```
POST /api/compare
Body: { "product_ids": [1, 2, 3] }
Response: {
    "comparison": {
        "products": [...],
        "winner": { "id": 1, "reason": "..." },
        "radar_data": [...],
        "matrix": [...]
    }
}
```

### Nis Kesif

```
GET /api/discover/{category}
Query: ?min_demand=6&max_competition=4&min_margin=30
Response: {
    "niches": [
        {
            "name": "bambu dis fircasi",
            "opportunity_score": 8.2,
            "best_market": "DE",
            "why": "..."
        },
        ...
    ]
}
```

### Watchlist

```
GET /api/watchlist
Response: { "items": [...] }

POST /api/watchlist
Body: {
    "product_id": 1,
    "country_code": "DE",
    "alerts": { "price_drop": 15, "new_competitor": true }
}

DELETE /api/watchlist/{id}

GET /api/watchlist/alerts
Response: { "alerts": [...] }  -- Tetiklenmis alarmlar
```

### Raporlar

```
GET /api/reports
Query: ?type=full_analysis&product_id=1
Response: { "reports": [...] }

GET /api/reports/{id}
Response: { "report": { "title": "...", "content": "...", "data_snapshot": {...} } }

POST /api/reports/generate
Body: { "product_id": 1, "type": "full_analysis" }
Response: { "report_id": 5, "status": "generating" }
```

### Ulke Verileri

```
GET /api/countries
Response: { "countries": [...] }

GET /api/countries/{code}
Response: { "country": { "code": "DE", "name": "Almanya", "gdp": ..., "shipping": ... } }
```

## WebSocket (Gercek Zamanli)

```
WS /ws/analyze/{task_id}

Mesajlar:
  { "event": "progress", "step": "scanning_amazon_de", "progress": 25 }
  { "event": "progress", "step": "scanning_amazon_us", "progress": 40 }
  { "event": "progress", "step": "calculating_scores", "progress": 75 }
  { "event": "complete", "result": {...} }
  { "event": "error", "message": "Amazon rate limit" }
```

## Hata Kodlari

| Kod | Anlami |
|-----|--------|
| 400 | Gecersiz istek (eksik parametre) |
| 404 | Urun/rapor bulunamadi |
| 429 | Rate limit asildi |
| 500 | Sunucu hatasi |
| 503 | Dis kaynak erisilemez (Amazon down vb.) |

## Auth

```
Header: Authorization: Bearer <api_key>

Rate Limits:
  - Analiz: 10/saat
  - Sorgular: 100/dakika
  - Watchlist: 50 urun max
```
