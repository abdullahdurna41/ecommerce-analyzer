# Dosya & Klasor Yapisi

```
ecommerce-analyzer/
│
├── docs/                                # Proje dokumantasyonu
│   ├── 01-PROJE-OZETI.md
│   ├── 02-MIMARI-TASARIM.md
│   ├── 03-VERI-MODELI.md
│   ├── 04-SKORLAMA-ALGORITMASI.md
│   ├── 05-YOL-HARITASI.md
│   ├── 06-API-TASARIMI.md
│   └── 07-DOSYA-YAPISI.md
│
├── main.py                              # Ana orkestrator — giris noktasi
├── config.py                            # API anahtarlari, ayarlar, sabitler
├── requirements.txt                     # Python paket bagimliliklari
├── .env                                 # Ortam degiskenleri (git'e eklenmez)
├── .env.example                         # Ornek .env dosyasi
├── .gitignore
├── README.md
│
├── agents/                              # Claude Agent SDK subagent tanimlari
│   ├── __init__.py
│   ├── orchestrator.py                  # Ana ajan — komut yonlendirme
│   ├── product_scanner.py               # Urun tarayici subagent
│   ├── market_analyzer.py               # Pazar analizci subagent
│   └── report_generator.py              # Rapor olusturucu subagent
│
├── mcp_servers/                         # Custom MCP sunuculari
│   ├── __init__.py
│   ├── google_trends_server.py          # Google Trends MCP
│   ├── marketplace_server.py            # Amazon/eBay/AliExpress MCP
│   ├── database_server.py               # SQLite/PostgreSQL MCP
│   └── trade_data_server.py             # Ticaret verisi MCP
│
├── scoring/                             # Skorlama motoru
│   ├── __init__.py
│   ├── opportunity_scorer.py            # Ana skorlama sinifi
│   ├── weights.py                       # Agirlik konfigurasyonu
│   └── normalizers.py                   # Veri normalizasyon fonksiyonlari
│
├── database/                            # Veritabani yonetimi
│   ├── schema.sql                       # Tablo tanimlari (tum tablolar)
│   ├── seed_countries.sql               # Ulke referans verisi
│   └── migrations/                      # Veritabani versiyon gecisleri
│       ├── 001_initial.sql
│       └── ...
│
├── telegram_bot/                        # Telegram bot (Faz 4)
│   ├── __init__.py
│   ├── bot.py                           # Bot giris noktasi
│   ├── handlers.py                      # Komut isleyiciler
│   └── formatters.py                    # Mesaj formatlayicilar
│
├── web_dashboard/                       # Web arayuzu (Faz 4)
│   ├── frontend/                        # Next.js uygulamasi
│   │   ├── package.json
│   │   ├── src/
│   │   │   ├── app/                     # Next.js app router
│   │   │   │   ├── page.tsx             # Ana sayfa
│   │   │   │   ├── product/[id]/page.tsx
│   │   │   │   ├── compare/page.tsx
│   │   │   │   ├── discover/page.tsx
│   │   │   │   └── watchlist/page.tsx
│   │   │   └── components/             # React bilesenler
│   │   │       ├── ScoreCard.tsx
│   │   │       ├── TrendChart.tsx
│   │   │       ├── RadarChart.tsx
│   │   │       ├── CountryTable.tsx
│   │   │       └── ProductSearch.tsx
│   │   └── ...
│   │
│   └── api/                             # FastAPI backend
│       ├── __init__.py
│       ├── main.py                      # FastAPI giris noktasi
│       ├── routes/
│       │   ├── analyze.py
│       │   ├── products.py
│       │   ├── compare.py
│       │   ├── discover.py
│       │   ├── watchlist.py
│       │   └── reports.py
│       ├── models.py                    # Pydantic modeller
│       └── auth.py                      # Kimlik dogrulama
│
├── data/                                # Veri dosyalari
│   ├── ecommerce.db                     # SQLite veritabani
│   └── reports/                         # Olusturulan rapor dosyalari
│       └── ...
│
└── tests/                               # Testler
    ├── test_scorer.py
    ├── test_database_mcp.py
    ├── test_trends_mcp.py
    └── test_orchestrator.py
```
