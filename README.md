# E-Ticaret Pazar Analiz Sistemi

Bir urun adi verildiginde, dunyadaki farkli pazarlarda talep, rekabet, kar marji ve trend analizini yaparak **"nerede ne satilmali"** sorusuna veri tabanli cevap ureten akilli sistem.

## Tech Stack

- **Claude Agent SDK** — Otonom AI ajan orkestrasyonu
- **MCP (Model Context Protocol)** — Dis sistemlere baglanma
- **Playwright MCP** — Tarayici otomasyonu
- **SQLite** — Veri depolama
- **Claude AI** — Analiz ve raporlama

## Hizli Baslangic

```bash
# 1. Klonla
git clone <repo-url>
cd ecommerce-analyzer

# 2. Ortam degiskenlerini ayarla
cp .env.example .env
# .env dosyasini duzenle, ANTHROPIC_API_KEY ekle

# 3. Bagimliliklari yukle
pip install -r requirements.txt

# 4. Veritabanini olustur
sqlite3 data/ecommerce.db < database/schema.sql
sqlite3 data/ecommerce.db < database/seed_countries.sql

# 5. Calistir
python main.py "bambu dis fircasi arastir"
```

## Proje Yapisi

```
ecommerce-analyzer/
├── agents/          # Subagent tanimlari
├── mcp_servers/     # Custom MCP sunuculari
├── scoring/         # Skorlama algoritmasi
├── database/        # SQL sema & seed data
├── telegram_bot/    # Telegram bot (Faz 4)
├── web_dashboard/   # Web arayuzu (Faz 4)
├── data/            # Veritabani & raporlar
└── docs/            # Proje dokumantasyonu
```

## Dokumantasyon

| Dosya | Icerik |
|-------|--------|
| [01-PROJE-OZETI](docs/01-PROJE-OZETI.md) | Vizyon, stack, genel bakis |
| [02-MIMARI-TASARIM](docs/02-MIMARI-TASARIM.md) | Sistem mimarisi, subagent'lar, MCP |
| [03-VERI-MODELI](docs/03-VERI-MODELI.md) | Tablo tanimlari, iliskiler |
| [04-SKORLAMA-ALGORITMASI](docs/04-SKORLAMA-ALGORITMASI.md) | Firsat skoru hesaplama |
| [05-YOL-HARITASI](docs/05-YOL-HARITASI.md) | MVP'den uretime 5 faz |
| [06-API-TASARIMI](docs/06-API-TASARIMI.md) | REST API, WebSocket, komutlar |
| [07-DOSYA-YAPISI](docs/07-DOSYA-YAPISI.md) | Klasor & dosya organizasyonu |
