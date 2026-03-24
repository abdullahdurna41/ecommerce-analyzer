"""
Firsat Skoru Hesaplama Motoru

Bir urunun belirli bir ulke pazarindaki potansiyelini 1-10 arasi olcer.

FIRSAT_SKORU = (Talep x 0.30) + (Dusuk_Rekabet x 0.25) +
               (Kar_Marji x 0.25) + (Trend x 0.12) +
               (Pazar_Erisim x 0.08)
"""
from scoring.weights import WEIGHTS, BSR_THRESHOLDS, REVIEW_THRESHOLDS, SELLER_THRESHOLDS


class OpportunityScorer:
    """Urun x Ulke firsat skorunu hesaplar."""

    def __init__(self, weights: dict | None = None):
        self.weights = weights or WEIGHTS

    def calculate(
        self,
        product: dict,
        market_data: dict,
        trend_data: dict,
        country: dict,
    ) -> dict:
        """Tam firsat skoru hesapla."""
        scores = {
            "demand": self._demand_score(market_data, trend_data),
            "competition": self._competition_score(market_data),
            "profit_margin": self._profit_score(product, market_data, country),
            "trend": self._trend_score(trend_data),
            "market_access": self._access_score(country),
        }

        total = sum(scores[k] * self.weights[k] for k in scores)
        confidence = self._confidence_level(market_data, trend_data)

        return {
            "scores": {k: round(v, 2) for k, v in scores.items()},
            "total": round(total, 2),
            "confidence": confidence,
            "recommendation": self._recommendation(total, confidence),
        }

    # ── Talep Skoru (1-10) ──

    def _demand_score(self, market: dict, trend: dict) -> float:
        trend_val = trend.get("trend_value", 0)
        trend_s = min(10, max(1, trend_val / 10))

        bsr = market.get("bsr", 999999)
        bsr_s = self._threshold_score(bsr, BSR_THRESHOLDS, reverse=True)

        reviews = market.get("avg_review_count", 0)
        rev_s = self._threshold_score(reviews, REVIEW_THRESHOLDS)

        return (trend_s * 0.40) + (bsr_s * 0.30) + (rev_s * 0.30)

    # ── Rekabet Skoru (1-10, dusuk rekabet = yuksek skor) ──

    def _competition_score(self, market: dict) -> float:
        sellers = market.get("seller_count", 0)
        sel_s = self._threshold_score(sellers, SELLER_THRESHOLDS, reverse=True)

        comp_reviews = market.get("avg_review_count", 0)
        cr_thresholds = {20: 10, 50: 8, 100: 7, 300: 5, 500: 4, 1000: 3}
        cr_s = self._threshold_score(comp_reviews, cr_thresholds, reverse=True)

        top_share = market.get("top_seller_share", 50)
        if top_share >= 80:
            ts_s = 2
        elif top_share >= 60:
            ts_s = 4
        elif top_share >= 40:
            ts_s = 6
        elif top_share >= 20:
            ts_s = 8
        else:
            ts_s = 10

        return (sel_s * 0.40) + (cr_s * 0.30) + (ts_s * 0.30)

    # ── Kar Marji Skoru (1-10) ──

    def _profit_score(self, product: dict, market: dict, country: dict) -> float:
        sell_price = market.get("price_usd") or market.get("price_avg", 0)
        supply = (
            product.get("supply_price_min", 0) + product.get("supply_price_max", 0)
        ) / 2 or product.get("supply_price_avg", 0)
        # Kargo maliyeti: kg basina maliyet x tahmini urun agirligi (kg)
        shipping_per_kg = country.get("avg_shipping_cost", 5)
        product_weight_kg = product.get("weight_kg", 0.2)  # Varsayilan 200g
        shipping = shipping_per_kg * product_weight_kg
        commission_rate = 0.15
        customs_rate = country.get("customs_duty_avg", 5) / 100
        marketing_rate = 0.10

        if sell_price <= 0:
            return 1.0

        total_cost = (
            supply
            + shipping
            + (sell_price * commission_rate)
            + (sell_price * customs_rate)
            + (sell_price * marketing_rate)
        )

        margin = (sell_price - total_cost) / sell_price

        if margin >= 0.60:
            return 10.0
        elif margin >= 0.50:
            return 9.0
        elif margin >= 0.45:
            return 8.0
        elif margin >= 0.40:
            return 7.0
        elif margin >= 0.35:
            return 6.0
        elif margin >= 0.30:
            return 5.0
        elif margin >= 0.25:
            return 4.0
        elif margin >= 0.20:
            return 3.0
        elif margin >= 0.15:
            return 2.0
        else:
            return 1.0

    # ── Trend Skoru (1-10) ──

    def _trend_score(self, trend: dict) -> float:
        direction = trend.get("trend_direction", "stable")
        yoy = trend.get("yoy_change", 0)

        dir_scores = {"rising": 8, "stable": 5, "declining": 2}
        base = dir_scores.get(direction, 5)

        if yoy > 50:
            base = min(10, base + 2)
        elif yoy > 20:
            base = min(10, base + 1)
        elif yoy < -50:
            base = max(1, base - 2)
        elif yoy < -20:
            base = max(1, base - 1)

        return float(base)

    # ── Pazar Erisim Skoru (1-10) ──

    def _access_score(self, country: dict) -> float:
        shipping_days = country.get("avg_shipping_days", 30)
        ecom = country.get("ecommerce_penetration", 50)

        if shipping_days <= 5:
            ship_s = 10
        elif shipping_days <= 10:
            ship_s = 8
        elif shipping_days <= 15:
            ship_s = 6
        elif shipping_days <= 25:
            ship_s = 4
        else:
            ship_s = 2

        ecom_s = min(10, max(1, ecom / 10))

        return (ship_s * 0.50) + (ecom_s * 0.50)

    # ── Yardimci Metodlar ──

    def _threshold_score(
        self, value: float, thresholds: dict, reverse: bool = False
    ) -> float:
        """Esik degerlerine gore skor donusumu."""
        sorted_keys = sorted(thresholds.keys(), reverse=reverse)
        for threshold in sorted_keys:
            if reverse:
                if value <= threshold:
                    continue
                return thresholds[threshold]
            else:
                if value >= threshold:
                    return thresholds[threshold]
        # Hicbir esige uymadiysa en dusuk skoru don
        if reverse:
            return thresholds[sorted_keys[-1]]
        return 2.0

    def _confidence_level(self, market: dict, trend: dict) -> int:
        """Veri kalitesine gore guvenilirlik yuzdesi."""
        factors = 0
        total = 5
        if market.get("price_avg") or market.get("price_usd"):
            factors += 1
        if market.get("seller_count"):
            factors += 1
        if market.get("bsr"):
            factors += 1
        if trend.get("trend_value"):
            factors += 1
        if market.get("avg_review_count"):
            factors += 1
        return round((factors / total) * 100)

    def _recommendation(self, score: float, confidence: int) -> str:
        """Skor + guvenilirlik → oneri."""
        if confidence < 40:
            return "insufficient_data"
        if score >= 8.0:
            return "strong_opportunity"
        elif score >= 6.5:
            return "good_opportunity"
        elif score >= 5.0:
            return "moderate"
        elif score >= 3.5:
            return "weak"
        else:
            return "avoid"
