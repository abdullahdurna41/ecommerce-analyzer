-- ============================================
-- E-Ticaret Pazar Analiz Sistemi
-- Veritabani Semasi
-- ============================================

-- Urun Bilgileri
CREATE TABLE IF NOT EXISTS products (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    name_en         TEXT,
    category        TEXT,
    subcategory     TEXT,
    keywords        TEXT,                       -- JSON array

    -- Tedarik Bilgileri
    supply_price_min    REAL,
    supply_price_max    REAL,
    supply_source       TEXT,
    moq                 INTEGER,

    -- Meta
    first_scanned_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_scanned_at     DATETIME,
    scan_count          INTEGER DEFAULT 0,
    status              TEXT DEFAULT 'active'
);

-- Pazar Verileri (Ulke x Urun x Platform)
CREATE TABLE IF NOT EXISTS market_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,
    platform        TEXT NOT NULL,

    -- Fiyat Verileri
    price_min       REAL,
    price_max       REAL,
    price_avg       REAL,
    price_currency  TEXT,
    price_usd       REAL,

    -- Rekabet Verileri
    seller_count        INTEGER,
    listing_count       INTEGER,
    avg_review_count    INTEGER,
    avg_rating          REAL,
    top_seller_share    REAL,

    -- Satis Gostergeleri
    bsr                 INTEGER,
    estimated_monthly_sales INTEGER,

    scanned_at      DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Trend Verileri (Zaman Serisi)
CREATE TABLE IF NOT EXISTS trend_data (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,

    trend_value     INTEGER,
    trend_period    TEXT,

    trend_direction TEXT,
    trend_velocity  REAL,
    yoy_change      REAL,

    recorded_at     DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Ulke Profilleri (Referans)
CREATE TABLE IF NOT EXISTS country_profiles (
    country_code        TEXT PRIMARY KEY,
    country_name        TEXT NOT NULL,
    country_name_tr     TEXT,

    gdp_per_capita      REAL,
    population          INTEGER,
    internet_penetration REAL,
    ecommerce_penetration REAL,
    ecommerce_market_size REAL,

    avg_shipping_cost   REAL,
    avg_shipping_days   INTEGER,
    customs_duty_avg    REAL,
    vat_rate            REAL,

    dominant_platforms  TEXT,                    -- JSON
    payment_methods     TEXT,                    -- JSON

    primary_language    TEXT,
    eco_consciousness   REAL,

    updated_at          DATETIME
);

-- Hesaplanan Skorlar
CREATE TABLE IF NOT EXISTS opportunity_scores (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT NOT NULL,

    demand_score        REAL,
    competition_score   REAL,
    profit_margin_score REAL,
    trend_score         REAL,
    market_access_score REAL,

    total_score         REAL,
    confidence_level    REAL,

    ai_summary          TEXT,
    ai_recommendation   TEXT,

    calculated_at       DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Watchlist & Alarmlar
CREATE TABLE IF NOT EXISTS watchlist (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL,
    country_code    TEXT,

    alert_price_drop_pct    REAL DEFAULT 15,
    alert_new_competitor    BOOLEAN DEFAULT 1,
    alert_trend_change      BOOLEAN DEFAULT 1,
    alert_bsr_change_pct    REAL DEFAULT 20,

    active              BOOLEAN DEFAULT 1,
    last_alert_at       DATETIME,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Raporlar
CREATE TABLE IF NOT EXISTS reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER,
    report_type     TEXT NOT NULL,

    title           TEXT,
    content         TEXT NOT NULL,
    data_snapshot   TEXT,

    delivered_via   TEXT,
    delivered_at    DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indeksler
CREATE INDEX IF NOT EXISTS idx_market_product_country ON market_snapshots(product_id, country_code);
CREATE INDEX IF NOT EXISTS idx_market_scanned ON market_snapshots(scanned_at);
CREATE INDEX IF NOT EXISTS idx_trend_product_country ON trend_data(product_id, country_code);
CREATE INDEX IF NOT EXISTS idx_scores_total ON opportunity_scores(total_score DESC);
CREATE INDEX IF NOT EXISTS idx_scores_product ON opportunity_scores(product_id, country_code);
