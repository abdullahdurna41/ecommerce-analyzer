# E-Ticaret Pazar Analiz Sistemi — Proje Ozeti

## Vizyon

Bir urun adi veya kategori verildiginde, dunyadaki farkli pazarlarda talep, rekabet, kar marji ve trend analizini yaparak "nerede ne satilmali" sorusuna veri tabanli cevap ureten akilli bir sistem.

## Temel Sorular

- Hangi ulkelerde talep yuksek?
- Rekabet ne durumda?
- Fiyat araliklari nasil?
- Trend yukseliyor mu dusuyor mu?
- Kar marji potansiyeli ne?

## Teknoloji Stack

| Katman | Teknoloji | Rol |
|--------|-----------|-----|
| **Orkestrasyon** | Claude Agent SDK (Python) | Ana ajan dongusu, subagent yonetimi |
| **Veri Toplama** | MCP Sunuculari (custom) | Google Trends, Marketplace API'leri |
| **Tarayici** | Playwright MCP | API olmayan siteleri tarama |
| **Veritabani** | SQLite → PostgreSQL | Urun/pazar verileri |
| **AI Analiz** | Claude (built-in) | Raporlama, yorumlama |
| **Arayuz** | Telegram Bot + Web Dashboard | Kullanici etkilesimi |

## Neden Bu Stack?

### Claude Agent SDK
- Otonom ajanlar programlanabilir
- Dosya okuma/yazma, komut calistirma
- Karmasik is akislari tanimlanabilir
- Subagent destegi (paralel calisan alt ajanlar)
- Built-in tools: Read, Write, Edit, Bash, WebSearch, WebFetch

### MCP (Model Context Protocol)
- USB-C gibi — tek standart, her seye baglanir
- Veritabanlari, API'ler, arama motorlari
- Hazir MCP sunuculari ekosistemi var
- Claude Code, VS Code, Cursor, ChatGPT destekliyor

### Claude Computer Use
- Tarayici/masaustu kontrolu
- Screenshot alir, mouse/klavye kullanir
- API olmayan her siteyi tarayabilir
- Yedek katman olarak kullanilir

## Mimari Genel Bakis

```
KULLANICI (Telegram / Web)
       │
       ▼
ANA AJAN (Claude Agent SDK — Orkestrator)
       │
       ├──► product-scanner (subagent)
       ├──► market-analyzer (subagent)
       └──► report-generator (subagent)
              │
              ▼
        MCP SUNUCULARI
        ├── google-trends-mcp
        ├── marketplace-mcp
        ├── database-mcp
        ├── playwright-mcp
        └── trade-data-mcp
```
