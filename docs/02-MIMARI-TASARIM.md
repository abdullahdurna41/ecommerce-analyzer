# Mimari Tasarim

## Sistem Mimarisi

```
┌─────────────────────────────────────────────────────────┐
│                    ANA AJAN (Orkestrator)                │
│              Claude Agent SDK — query() loop             │
│                                                          │
│   prompt: "Kullanici komutunu yorumla ve uygun           │
│            subagent'lari calistir"                        │
│                                                          │
│   allowed_tools: [Agent, Read, Write, Bash, WebSearch]   │
├──────────┬──────────────┬──────────────┬────────────────┤
│          │              │              │                 │
│  ┌───────▼──────┐ ┌─────▼──────┐ ┌────▼───────┐        │
│  │ SUBAGENT:    │ │ SUBAGENT:  │ │ SUBAGENT:  │        │
│  │ product-     │ │ market-    │ │ report-    │        │
│  │ scanner      │ │ analyzer   │ │ generator  │        │
│  │              │ │            │ │            │        │
│  │ tools:       │ │ tools:     │ │ tools:     │        │
│  │ - WebSearch  │ │ - Read     │ │ - Read     │        │
│  │ - WebFetch   │ │ - Bash     │ │ - Write    │        │
│  │ - Bash       │ │ - Read     │ │ - WebSearch│        │
│  │ - Write      │ │ - Write    │ │            │        │
│  └──────┬───────┘ └─────┬──────┘ └────┬───────┘        │
│         │               │              │                 │
├─────────▼───────────────▼──────────────▼────────────────┤
│                     MCP SUNUCULARI                       │
│                                                          │
│  ┌────────────┐ ┌──────────────┐ ┌───────────────┐      │
│  │ google-    │ │ marketplace- │ │ database-     │      │
│  │ trends-mcp │ │ mcp          │ │ mcp           │      │
│  │            │ │              │ │               │      │
│  │ Tools:     │ │ Tools:       │ │ Tools:        │      │
│  │ -get_trend │ │ -search_amz  │ │ -save_product │      │
│  │ -compare   │ │ -search_ebay │ │ -get_product  │      │
│  │ -rising    │ │ -get_prices  │ │ -save_market  │      │
│  │            │ │ -get_reviews │ │ -query_data   │      │
│  └────────────┘ └──────────────┘ └───────────────┘      │
│                                                          │
│  ┌────────────┐ ┌──────────────┐                         │
│  │ playwright │ │ trade-data-  │                         │
│  │ -mcp       │ │ mcp          │                         │
│  │ (browser)  │ │              │                         │
│  │            │ │ Tools:       │                         │
│  │ Tools:     │ │ -get_imports │                         │
│  │ -navigate  │ │ -get_tariffs │                         │
│  │ -click     │ │ -get_gdp     │                         │
│  │ -screenshot│ │              │                         │
│  └────────────┘ └──────────────┘                         │
└─────────────────────────────────────────────────────────┘
```

## Subagent Detaylari

### product-scanner
- **Gorev:** Marketplace'lerden urun verisi toplamak
- **Veri kaynaklari:** Amazon (US/DE/UK/FR/JP), AliExpress, eBay, Google Trends
- **Cikti:** Urun bilgileri + fiyat/rekabet verileri JSON

### market-analyzer
- **Gorev:** Ham veriyi yorumlayip firsat skoru uretmek
- **Girdi:** product-scanner ciktisi + ulke profilleri
- **Cikti:** Ulke bazli firsat skorlari + siralama

### report-generator
- **Gorev:** Claude ile insan-okunur analiz raporu
- **Rapor tipleri:** full_analysis, quick_summary, comparison, niche_discovery
- **Cikti:** Turkce, uygulanabilir oneriler iceren rapor

## MCP Sunucu Detaylari

### google-trends-mcp
```
Tools:
  get_trend(keyword, country, period) → trend degerleri + yon
  compare_trends(keywords[], country) → karsilastirma
  rising_queries(keyword, country) → yukselen aramalar
```

### marketplace-mcp
```
Tools:
  search_amazon(query, country, limit) → fiyat, satici, BSR, review
  search_ebay(query, country) → fiyat, listeleme
  search_aliexpress(query, sort) → tedarik fiyati, MOQ
  get_product_detail(asin, country) → detayli bilgi
```

### database-mcp
```
Tools:
  save_product(data) → product_id
  save_market_snapshot(data) → snapshot_id
  get_opportunity_ranking(product_id, min_score) → ulke siralamaları
  query_data(sql) → read-only sorgu sonucu
```

### trade-data-mcp
```
Tools:
  get_imports(country, hs_code) → ithalat verileri
  get_tariffs(from_country, to_country, category) → gumruk oranlari
  get_gdp(country) → ekonomik veriler
```

## Agent SDK Uygulama Yapisi

```python
import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition

AGENTS = {
    "product-scanner": AgentDefinition(
        description="Marketplace'lerden urun verisi toplayan ajan",
        prompt="...",
        tools=["WebSearch", "WebFetch", "Bash", "Write", "Read"],
    ),
    "market-analyzer": AgentDefinition(
        description="Pazar verilerini analiz eden ve skorlayan ajan",
        prompt="...",
        tools=["Read", "Write", "Bash"],
    ),
    "report-generator": AgentDefinition(
        description="Insan-okunur analiz raporu olusturan ajan",
        prompt="...",
        tools=["Read", "WebSearch", "Write"],
    ),
}

async def run_analysis(user_command: str):
    async for message in query(
        prompt=f"Kullanici komutu: {user_command}",
        options=ClaudeAgentOptions(
            allowed_tools=["Agent", "Read", "Write", "Bash", "WebSearch"],
            agents=AGENTS,
            mcp_servers={
                "google-trends": {"command": "python", "args": ["mcp_servers/google_trends_server.py"]},
                "marketplace":   {"command": "python", "args": ["mcp_servers/marketplace_server.py"]},
                "database":      {"command": "python", "args": ["mcp_servers/database_server.py"]},
                "playwright":    {"command": "npx",    "args": ["@playwright/mcp@latest"]},
            },
        ),
    ):
        if hasattr(message, "result"):
            return message.result
```
