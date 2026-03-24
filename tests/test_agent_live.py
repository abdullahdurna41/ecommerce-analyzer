"""
Agent SDK Canli Test

Tam orkestrasyon: product-scanner → skorlama → rapor
Google Trends'ten canli veri ceker, Claude ile analiz yapar.
"""
import os
import sys
import asyncio
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Env
os.environ.pop("CLAUDECODE", None)
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from claude_agent_sdk import query, ClaudeAgentOptions

DATABASE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce.db")


async def run_agent_analysis(product_name: str):
    print(f"\n{'='*60}")
    print(f"  Agent SDK Canli Analiz: {product_name}")
    print(f"{'='*60}\n")

    prompt = f"""
Sen bir e-ticaret pazar analiz uzmanısin.

GOREV: "{product_name}" urununu analiz et.

ADIMLAR:

1. Google Trends MCP sunucusunu kullanarak su ulkelerde trend verisi al:
   US, DE, UK
   - get_trend aracini kullan

2. Toplanan trend verilerini database-mcp ile kaydet:
   - Oncelikle save_product ile urunu kaydet
   - Sonra her ulke icin save_trend ile trend verisini kaydet

3. Sonuclari ozetle:
   - Her ulke icin trend degeri ve yonu
   - En iyi pazar hangisi ve neden
   - Kisa bir oneri

Turkce yaz, kisa ve oz ol.
"""

    mcp_servers = {
        "database": {
            "command": sys.executable,
            "args": [os.path.join(os.path.dirname(__file__), "..", "mcp_servers", "database_server.py")],
            "env": {"DATABASE_PATH": DATABASE_PATH},
        },
        "google-trends": {
            "command": sys.executable,
            "args": [os.path.join(os.path.dirname(__file__), "..", "mcp_servers", "google_trends_server.py")],
        },
    }

    async for msg in query(
        prompt=prompt,
        options=ClaudeAgentOptions(
            allowed_tools=[
                "Read", "Write", "Bash",
                "mcp__google-trends__get_trend",
                "mcp__google-trends__compare_trends",
                "mcp__google-trends__rising_queries",
                "mcp__google-trends__trending_searches",
                "mcp__database__save_product",
                "mcp__database__get_product",
                "mcp__database__list_products",
                "mcp__database__save_market_snapshot",
                "mcp__database__get_market_data",
                "mcp__database__save_trend",
                "mcp__database__save_score",
                "mcp__database__get_opportunity_ranking",
                "mcp__database__get_country_profile",
                "mcp__database__list_countries",
                "mcp__database__query_data",
                "mcp__database__save_report",
            ],
            mcp_servers=mcp_servers,
            permission_mode="acceptEdits",
            max_turns=15,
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
    asyncio.run(run_agent_analysis(product))
