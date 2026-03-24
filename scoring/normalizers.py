"""
Veri normalizasyon yardimcilari.
Para birimi donusumleri, birim standardizasyonu vb.
"""

# Yaklasik kur oranlari (USD bazli) — gercek sistemde API'den cekilir
EXCHANGE_RATES = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.26,
    "TRY": 0.029,
    "JPY": 0.0067,
    "CAD": 0.74,
    "AUD": 0.65,
    "SEK": 0.096,
    "PLN": 0.25,
    "BRL": 0.19,
    "MXN": 0.058,
    "INR": 0.012,
    "KRW": 0.00074,
    "AED": 0.27,
    "SAR": 0.27,
    "SGD": 0.74,
}


def to_usd(amount: float, currency: str) -> float:
    """Verilen para biriminden USD'ye cevir."""
    rate = EXCHANGE_RATES.get(currency.upper(), 1.0)
    return round(amount * rate, 2)


def normalize_price(price_min: float, price_max: float) -> float:
    """Min/max fiyattan ortalama hesapla."""
    if price_min and price_max:
        return round((price_min + price_max) / 2, 2)
    return price_min or price_max or 0.0
