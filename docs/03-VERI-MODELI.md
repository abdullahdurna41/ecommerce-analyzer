# Veri Modeli

## ER Diyagrami

```
products (1) ──── (N) market_snapshots
    │                      │
    │                      │ (country_code)
    │                      │
    ├──── (N) trend_data   │
    │         │            │
    │         │ (country)  │
    │         ▼            ▼
    │    country_profiles ◄─┘
    │
    ├──── (N) opportunity_scores
    ├──── (N) watchlist
    └──── (N) reports
```

## Tablo Tanimlari

### products — Urun Bilgileri
```sql
CREATE TABLE products (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,              -- "Bambu Dis Fircasi"
    name_en         TEXT,                       -- "Bamboo Toothbrush"
    category        TEXT,                       -- "Kisisel Bakim"
    subcategory     TEXT,                       -- "Agiz Bakimi"
    keywords        TEXT,                       -- JSON: ["bamboo","eco","toothbrush"]

    -- Tedarik Bilgileri
    supply_price_min    REAL,                   -- USD
    supply_price_max    REAL,
    supply_source       TEXT,                   -- "AliExpress", "Alibaba", "1688"
    moq                 INTEGER,               -- Minimum Order Quantity

    -- Meta
    first_scanned_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_scanned_at     DATETIME,
    scan_count          INTEGER DEFAULT 0,
    status              TEXT DEFAULT 'active'   -- active, archived, watchlist
);
```

### market_snapshots — Pazar Verileri (Ulke x Urun x Platform)
```sql
CREATE TABLE market_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,              -- ISO 3166: 'DE','US','UK','TR'
    platform        TEXT NOT NULL,              -- 'amazon','ebay','trendyol','etsy'

    -- Fiyat Verileri
    price_min       REAL,
    price_max       REAL,
    price_avg       REAL,
    price_currency  TEXT,                      -- 'EUR','USD','GBP','TRY'
    price_usd       REAL,                      -- Normalize edilmis USD fiyat

    -- Rekabet Verileri
    seller_count        INTEGER,               -- Aktif satici sayisi
    listing_count       INTEGER,               -- Toplam listeleme
    avg_review_count    INTEGER,               -- Ortalama yorum sayisi
    avg_rating          REAL,                  -- Ortalama puan (1-5)
    top_seller_share    REAL,                  -- Ilk 3 saticinin pazar payi %

    -- Satis Gostergeleri
    bsr                 INTEGER,               -- Best Seller Rank
    estimated_monthly_sales INTEGER,           -- Tahmini aylik satis

    -- Zaman Damgasi
    scanned_at      DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

### trend_data — Trend Verileri (Zaman Serisi)
```sql
CREATE TABLE trend_data (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,

    -- Google Trends Verileri
    trend_value     INTEGER,                   -- 0-100 (Google Trends index)
    trend_period    TEXT,                       -- '2026-03' (aylik)

    -- Hesaplanan Metrikler
    trend_direction TEXT,                      -- 'rising','stable','declining'
    trend_velocity  REAL,                      -- Degisim hizi (son 3 ay ort.)
    yoy_change      REAL,                      -- Yillik degisim %

    recorded_at     DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

### country_profiles — Ulke Profilleri (Referans)
```sql
CREATE TABLE country_profiles (
    country_code        TEXT PRIMARY KEY,       -- 'DE','US','UK'
    country_name        TEXT NOT NULL,
    country_name_tr     TEXT,                   -- Turkce isim

    -- Ekonomik Veriler
    gdp_per_capita      REAL,                  -- USD
    population          INTEGER,
    internet_penetration REAL,                  -- %
    ecommerce_penetration REAL,                -- %
    ecommerce_market_size REAL,                -- Milyar USD

    -- Lojistik (Turkiye'den)
    avg_shipping_cost   REAL,                  -- USD/kg
    avg_shipping_days   INTEGER,
    customs_duty_avg    REAL,                  -- %
    vat_rate            REAL,                  -- %

    -- Platform Bilgileri
    dominant_platforms  TEXT,                   -- JSON: ["amazon","ebay"]
    payment_methods     TEXT,                   -- JSON: ["credit_card","paypal"]

    -- Dil/Kultur
    primary_language    TEXT,
    eco_consciousness   REAL,                  -- 1-10 (cevre bilinci)

    updated_at          DATETIME
);
```

### opportunity_scores — Hesaplanan Skorlar
```sql
CREATE TABLE opportunity_scores (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,

    -- Alt Skorlar (1-10)
    demand_score        REAL,
    competition_score   REAL,                  -- Dusuk rekabet = yuksek skor
    profit_margin_score REAL,
    trend_score         REAL,
    market_access_score REAL,                  -- Lojistik kolayligi

    -- Toplam Skor
    total_score         REAL,                  -- Agirlikli ortalama
    confidence_level    REAL,                  -- Veri guvenilirligi %

    -- AI Yorumu
    ai_summary          TEXT,                  -- Claude'un kisa degerlendirmesi
    ai_recommendation   TEXT,                  -- 'strong_buy','buy','hold','avoid'

    calculated_at       DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

### watchlist — Izleme Listesi & Alarmlar
```sql
CREATE TABLE watchlist (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT,                       -- NULL = tum ulkeler

    -- Alarm Kosullari
    alert_price_drop_pct    REAL DEFAULT 15,    -- %15 dususte uyar
    alert_new_competitor    BOOLEAN DEFAULT 1,
    alert_trend_change      BOOLEAN DEFAULT 1,
    alert_bsr_change_pct    REAL DEFAULT 20,

    -- Durum
    active              BOOLEAN DEFAULT 1,
    last_alert_at       DATETIME,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);
```

### reports — Raporlar
```sql
CREATE TABLE reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER,
    report_type     TEXT NOT NULL,              -- 'full_analysis','price_alert',
                                                -- 'trend_update','weekly_digest',
                                                -- 'niche_discovery'

    title           TEXT,
    content         TEXT NOT NULL,              -- AI tarafindan olusturulan rapor
    data_snapshot   TEXT,                       -- JSON: rapor anindaki ham veri

    delivered_via   TEXT,                       -- 'telegram','web','email'
    delivered_at    DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## Indeksler
```sql
CREATE INDEX idx_market_product_country ON market_snapshots(product_id, country_code);
CREATE INDEX idx_market_scanned ON market_snapshots(scanned_at);
CREATE INDEX idx_trend_product_country ON trend_data(product_id, country_code);
CREATE INDEX idx_scores_total ON opportunity_scores(total_score DESC);
CREATE INDEX idx_scores_product ON opportunity_scores(product_id, country_code);
```
