"""
Skorlama agirliklari ve esik degerleri.
"""

# Ana agirliklar (toplam = 1.0)
WEIGHTS = {
    "demand": 0.30,
    "competition": 0.25,
    "profit_margin": 0.25,
    "trend": 0.12,
    "market_access": 0.08,
}

# BSR → Skor donusumu (dusuk BSR = yuksek talep)
BSR_THRESHOLDS = {
    500: 10,
    1000: 9,
    2500: 8,
    5000: 7,
    10000: 6,
    25000: 5,
    50000: 4,
    100000: 3,
    999999: 2,
}

# Review sayisi → Skor donusumu
REVIEW_THRESHOLDS = {
    1000: 10,
    500: 8,
    200: 7,
    100: 6,
    50: 5,
    20: 4,
}

# Satici sayisi → Skor donusumu (dusuk satici = dusuk rekabet = iyi)
SELLER_THRESHOLDS = {
    10: 10,
    25: 9,
    50: 8,
    100: 7,
    200: 6,
    500: 4,
    1000: 3,
    9999: 1,
}
