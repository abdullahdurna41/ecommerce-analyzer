"""
Faz 2 — Tam Agent SDK Testi

Google Trends + Marketplace + Skorlama + Rapor
Tum MCP sunuculari birlikte calisir.
"""
import os
import sys
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("CLAUDECODE", None)
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from claude_agent_sdk import query, ClaudeAgentOptions

PROJECT_DIR = os.path.join(os.path.dirname(__file__), "..")
DATABASE_PATH = os.path.join(PROJECT_DIR, "data", "ecommerce.db")


async def run_full_analysis(product_name: str):
    print(f"\n{'='*60}")
    print(f"  Tam Pazar Analizi: {product_name}")
    print(f"{'='*60}\n")

    prompt = f"""
Sen bir e-ticaret pazar analiz uzmanısin.

GOREV: "{product_name}" urununu kapsamli analiz et.

ADIMLAR:

1. TREND ANALIZI:
   - google-trends MCP ile US, DE, UK icin trend verisi cek (get_trend)
   - Trend yonunu ve YoY degisimi belirle

2. MARKETPLACE ANALIZI:
   - marketplace MCP ile Amazon US ve Amazon DE'de urun ara (search_amazon)
   - Her pazar icin fiyat, review, satici bilgilerini al
   - 2 saniye bekle her istek arasinda (rate limit)

3. VERITABANINA KAYDET:
   - database MCP ile urunu kaydet (save_product)
   - Trend verilerini kaydet (save_trend)
   - Pazar verilerini kaydet (save_market_snapshot)

4. SKORLAMA:
   - database MCP'den ulke profillerini cek (get_country_profile)
   - Her ulke icin firsat skoru hesapla:
     * Talep skoru (trend + BSR + review sayisi)
     * Rekabet skoru (satici sayisi, pazar yogunlugu)
     * Kar marji skoru (satis - tedarik - kargo - komisyon)
     * Trend skoru (yon + momentum)
   - Skorlari kaydet (save_score)

5. RAPOR:
   - Turkce detayli rapor yaz
   - En iyi pazarlari sirala
   - Her pazar icin giris stratejisi oner
   - Raporu kaydet (save_report)

Turkce yaz. Somut verilerle destekle.
"""

    mcp_servers = {
        "database": {
            "command": sys.executable,
            "args": [os.path.join(PROJECT_DIR, "mcp_servers", "database_server.py")],
            "env": {"DATABASE_PATH": DATABASE_PATH},
        },
        "google-trends": {
            "command": sys.executable,
            "args": [os.path.join(PROJECT_DIR, "mcp_servers", "google_trends_server.py")],
        },
        "marketplace": {
            "command": sys.executable,
            "args": [os.path.join(PROJECT_DIR, "mcp_servers", "marketplace_server.py")],
        },
    }

    mcp_tools = [
        "Read", "Write", "Bash",
        # Google Trends
        "mcp__google-trends__get_trend",
        "mcp__google-trends__compare_trends",
        "mcp__google-trends__rising_queries",
        # Marketplace
        "mcp__marketplace__search_amazon",
        "mcp__marketplace__search_amazon_multi",
        "mcp__marketplace__search_ebay",
        "mcp__marketplace__search_aliexpress",
        "mcp__marketplace__search_trendyol",
        # Database
        "mcp__database__save_product",
        "mcp__database__get_product",
        "mcp__database__save_market_snapshot",
        "mcp__database__get_market_data",
        "mcp__database__save_trend",
        "mcp__database__save_score",
        "mcp__database__get_opportunity_ranking",
        "mcp__database__get_country_profile",
        "mcp__database__list_countries",
        "mcp__database__query_data",
        "mcp__database__save_report",
    ]

    async for msg in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            allowed_tools=mcp_tools,
            mcp_servers=mcp_servers,
            permission_mode="acceptEdits",
            max_turns=30,
        ),
    ):
        if hasattr(msg, "result"):
            print(f"\n{'─'*60}")
            print(f"SONUC:\n{msg.result}")
        elif hasattr(msg, "content"):
            for block in msg.content:
                if hasattr(block, "text") and block.text.strip():
                    print(block.text)

    print(f"\n{'='*60}")
    print(f"  ANALIZ TAMAMLANDI")
    print(f"{'='*60}")


if __name__ == "__main__":
    product = sys.argv[1] if len(sys.argv) > 1 else "bamboo toothbrush"
    asyncio.run(run_full_analysis(product))
