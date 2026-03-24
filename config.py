"""
E-Ticaret Pazar Analiz Sistemi — Konfigürasyon
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Claude API
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Veritabani
DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/ecommerce.db")

# Tarama Ayarlari
MAX_CONCURRENT_SCANS = int(os.getenv("MAX_CONCURRENT_SCANS", "3"))
SCAN_DELAY_SECONDS = int(os.getenv("SCAN_DELAY_SECONDS", "2"))

# Telegram (Faz 4)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")

# Log
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Hedef Ulkeler (varsayilan tarama listesi)
DEFAULT_COUNTRIES = ["US", "DE", "UK", "FR", "TR", "NL", "SE", "PL", "JP", "CA"]

# Platform Komisyon Oranlari (%)
PLATFORM_COMMISSIONS = {
    "amazon": 15,
    "ebay": 13,
    "trendyol": 12,
    "etsy": 12,
}

# Skorlama Agirliklari
SCORING_WEIGHTS = {
    "demand": 0.30,
    "competition": 0.25,
    "profit_margin": 0.25,
    "trend": 0.12,
    "market_access": 0.08,
}

# Ortalama pazarlama maliyeti (satis fiyatinin yüzdesi)
AVG_MARKETING_COST_PCT = 0.10
