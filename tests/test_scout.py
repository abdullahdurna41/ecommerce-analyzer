"""
Faz 3 — Otonom Urun Kesif Testi

Discovery MCP + Google Trends + Marketplace + Database
Tum MCP sunuculari birlikte calisarak otonom urun kesfeder.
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


async def run_scout():
    print(f"\n{'='*60}")
    print(f"  Otonom Urun Kesif Testi")
    print(f"{'='*60}\n")

    prompt = """
Sen otonom bir e-ticaret urun kesif uzmanisın.

GOREV: Otomatik olarak e-ticaret sitelerinde gez, firsat urunlerini kesfet
ve en iyi 3-5 tanesini detayli analiz et.

ADIMLAR:

1. KESIF:
   - discover_niches araci ile kitchen, beauty, sports kategorilerinde
     US ve DE pazarlarini tara
   - scan_amazon_movers ile kitchen kategorisinde hizla yukselen urunleri bul

2. ON ELEME:
   - En yuksek firsat skoruna sahip 3 urunu sec
   - evaluate_for_private_label ile PL uygunlugunu kontrol et

3. DERIN ANALIZ (secilen her urun icin):
   - Google Trends ile US, DE trend verisi cek (get_trend)
   - Amazon US'te urun ara (search_amazon)
   - database MCP ile urunu kaydet (save_product)
   - Trend verilerini kaydet (save_trend)
   - Pazar verilerini kaydet (save_market_snapshot)
   - Firsat skorlarini hesapla ve kaydet (save_score)

4. RAPOR:
   - Turkce firsat raporu yaz
   - save_report ile kaydet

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
        "discovery": {
            "command": sys.executable,
            "args": [os.path.join(PROJECT_DIR, "mcp_servers", "discovery_server.py")],
        },
    }

    mcp_tools = [
        "Read", "Write", "Bash",
        # Discovery
        "mcp__discovery__scan_amazon_bestsellers",
        "mcp__discovery__scan_amazon_movers",
        "mcp__discovery__scan_amazon_new_releases",
        "mcp__discovery__scan_trendyol_bestsellers",
        "mcp__discovery__scan_aliexpress_trending",
        "mcp__discovery__discover_niches",
        "mcp__discovery__evaluate_for_private_label",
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
            max_turns=40,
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
    print(f"  OTONOM KESIF TAMAMLANDI")
    print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(run_scout())
