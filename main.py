"""
E-Ticaret Pazar Analiz Sistemi — Ana Giris Noktasi

Kullanim:
    python main.py "bambu dis fircasi arastir"
    python main.py "trend bamboo toothbrush"
    python main.py "karsilastir bambu dis fircasi vs elektrikli dis fircasi"
"""
import asyncio
import sys
import os

from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition

from agents.orchestrator import ORCHESTRATOR_PROMPT
from agents.product_scanner import PRODUCT_SCANNER_PROMPT, PRODUCT_SCANNER_TOOLS
from agents.market_analyzer import MARKET_ANALYZER_PROMPT, MARKET_ANALYZER_TOOLS
from agents.report_generator import REPORT_GENERATOR_PROMPT, REPORT_GENERATOR_TOOLS
from agents.product_scout import PRODUCT_SCOUT_PROMPT, PRODUCT_SCOUT_TOOLS
from config import DATABASE_PATH


# ── Subagent Tanimlari ──

AGENTS = {
    "product-scanner": AgentDefinition(
        description="Marketplace'lerden ve Google Trends'ten urun verisi toplayan ajan. "
        "WebSearch ve WebFetch ile pazar verilerini tarar, "
        "google-trends-mcp ile trend verisi alir, "
        "database-mcp ile sonuclari kaydeder.",
        prompt=PRODUCT_SCANNER_PROMPT,
        tools=PRODUCT_SCANNER_TOOLS,
    ),
    "market-analyzer": AgentDefinition(
        description="Toplanan pazar verilerini analiz edip firsat skoru ureten ajan. "
        "Database'den verileri okur, skorlama algoritmasi uygular, "
        "ulkeleri siralar ve sonuclari kaydeder.",
        prompt=MARKET_ANALYZER_PROMPT,
        tools=MARKET_ANALYZER_TOOLS,
    ),
    "report-generator": AgentDefinition(
        description="Analiz sonuclarindan insan-okunur Turkce rapor olusturan ajan. "
        "En iyi pazarlari, giris stratejilerini, riskleri ve "
        "aksiyon planini iceren detayli rapor yazar.",
        prompt=REPORT_GENERATOR_PROMPT,
        tools=REPORT_GENERATOR_TOOLS,
    ),
    "product-scout": AgentDefinition(
        description="Otonom urun kesif ajani. E-ticaret sitelerinde otomatik "
        "gezinerek firsat urunlerini bulur, analiz eder, skorlar ve raporlar. "
        "Hicbir urun ismi gerekmez — kendin kesfeder.",
        prompt=PRODUCT_SCOUT_PROMPT,
        tools=PRODUCT_SCOUT_TOOLS,
    ),
}


# ── MCP Sunucu Konfigurasyonu ──

MCP_SERVERS = {
    "database": {
        "command": sys.executable,
        "args": [os.path.join(os.path.dirname(__file__), "mcp_servers", "database_server.py")],
        "env": {"DATABASE_PATH": DATABASE_PATH},
    },
    "google-trends": {
        "command": sys.executable,
        "args": [os.path.join(os.path.dirname(__file__), "mcp_servers", "google_trends_server.py")],
    },
    "marketplace": {
        "command": sys.executable,
        "args": [os.path.join(os.path.dirname(__file__), "mcp_servers", "marketplace_server.py")],
    },
    "discovery": {
        "command": sys.executable,
        "args": [os.path.join(os.path.dirname(__file__), "mcp_servers", "discovery_server.py")],
    },
}


async def run_analysis(user_command: str) -> str:
    """Ana analiz akisini baslatir."""
    print(f"\n{'='*60}")
    print(f"  E-Ticaret Pazar Analiz Sistemi")
    print(f"  Komut: {user_command}")
    print(f"{'='*60}\n")

    result_text = ""

    async for message in query(
        prompt=f"""
Kullanici komutu: "{user_command}"

{ORCHESTRATOR_PROMPT}

Simdi bu komutu isle ve uygun subagent'lari calistir.
""",
        options=ClaudeAgentOptions(
            allowed_tools=["Agent", "Read", "Write", "Bash", "WebSearch", "WebFetch"],
            agents=AGENTS,
            mcp_servers=MCP_SERVERS,
            permission_mode="acceptEdits",
        ),
    ):
        # Mesaj tipine gore islem
        if hasattr(message, "type"):
            if message.type == "assistant" and hasattr(message, "content"):
                # Claude'un metin ciktisi
                for block in message.content:
                    if hasattr(block, "text"):
                        print(block.text)
                        result_text += block.text
            elif message.type == "result" or hasattr(message, "result"):
                result = getattr(message, "result", str(message))
                print(f"\n{result}")
                result_text += str(result)

    return result_text


async def main():
    if len(sys.argv) < 2:
        print("Kullanim: python main.py \"<komut>\"")
        print()
        print("Ornekler:")
        print('  python main.py "bambu dis fircasi arastir"')
        print('  python main.py "trend bamboo toothbrush"')
        print('  python main.py "karsilastir bambu dis fircasi vs elektrikli dis fircasi"')
        print('  python main.py "kesfet"                    # Otonom urun kesfi')
        print('  python main.py "kesfet kitchen,beauty US,DE"  # Belirli kategoriler')
        sys.exit(1)

    command = " ".join(sys.argv[1:])
    await run_analysis(command)


if __name__ == "__main__":
    asyncio.run(main())
