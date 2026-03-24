"""
Skorlama Algoritmasi Testleri
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scoring.opportunity_scorer import OpportunityScorer


def test_high_opportunity():
    """Yuksek firsatli urun senaryosu: dusuk rekabet, yuksek talep, iyi marj."""
    scorer = OpportunityScorer()
    result = scorer.calculate(
        product={
            "supply_price_min": 0.25,
            "supply_price_max": 0.60,
        },
        market_data={
            "price_avg": 5.99,
            "price_usd": 5.99,
            "seller_count": 30,
            "avg_review_count": 150,
            "avg_rating": 4.2,
            "top_seller_share": 25,
            "bsr": 1500,
        },
        trend_data={
            "trend_value": 72,
            "trend_direction": "rising",
            "yoy_change": 35,
        },
        country={
            "avg_shipping_cost": 6.5,
            "avg_shipping_days": 8,
            "customs_duty_avg": 4,
            "ecommerce_penetration": 82,
        },
    )

    print(f"Yuksek Firsat Senaryosu:")
    print(f"  Skorlar: {result['scores']}")
    print(f"  Toplam:  {result['total']}")
    print(f"  Guven:   %{result['confidence']}")
    print(f"  Oneri:   {result['recommendation']}")
    print()

    assert result["total"] >= 6.0, f"Skor cok dusuk: {result['total']}"
    assert result["recommendation"] in ("strong_opportunity", "good_opportunity")
    assert result["confidence"] == 100


def test_low_opportunity():
    """Dusuk firsatli urun senaryosu: yuksek rekabet, dusuk marj."""
    scorer = OpportunityScorer()
    result = scorer.calculate(
        product={
            "supply_price_min": 8.0,
            "supply_price_max": 12.0,
        },
        market_data={
            "price_avg": 14.99,
            "price_usd": 14.99,
            "seller_count": 2000,
            "avg_review_count": 5000,
            "avg_rating": 4.5,
            "top_seller_share": 75,
            "bsr": 50000,
        },
        trend_data={
            "trend_value": 25,
            "trend_direction": "declining",
            "yoy_change": -30,
        },
        country={
            "avg_shipping_cost": 14,
            "avg_shipping_days": 20,
            "customs_duty_avg": 10,
            "ecommerce_penetration": 45,
        },
    )

    print(f"Dusuk Firsat Senaryosu:")
    print(f"  Skorlar: {result['scores']}")
    print(f"  Toplam:  {result['total']}")
    print(f"  Guven:   %{result['confidence']}")
    print(f"  Oneri:   {result['recommendation']}")
    print()

    assert result["total"] < 5.0, f"Skor cok yuksek: {result['total']}"
    assert result["recommendation"] in ("weak", "avoid")


def test_insufficient_data():
    """Yetersiz veri senaryosu."""
    scorer = OpportunityScorer()
    result = scorer.calculate(
        product={"supply_price_min": 0, "supply_price_max": 0},
        market_data={},
        trend_data={},
        country={"avg_shipping_days": 15, "ecommerce_penetration": 60},
    )

    print(f"Yetersiz Veri Senaryosu:")
    print(f"  Skorlar: {result['scores']}")
    print(f"  Toplam:  {result['total']}")
    print(f"  Guven:   %{result['confidence']}")
    print(f"  Oneri:   {result['recommendation']}")
    print()

    assert result["confidence"] < 40
    assert result["recommendation"] == "insufficient_data"


def test_turkey_market():
    """Turkiye pazari ozel senaryosu: dusuk kargo, dusuk alim gucu."""
    scorer = OpportunityScorer()
    result = scorer.calculate(
        product={"supply_price_min": 0.30, "supply_price_max": 0.50},
        market_data={
            "price_avg": 2.60,  # ~89.90 TRY
            "price_usd": 2.60,
            "seller_count": 35,
            "avg_review_count": 45,
            "bsr": 500,
            "top_seller_share": 30,
        },
        trend_data={
            "trend_value": 55,
            "trend_direction": "rising",
            "yoy_change": 20,
        },
        country={
            "avg_shipping_cost": 2.0,
            "avg_shipping_days": 3,
            "customs_duty_avg": 0,
            "ecommerce_penetration": 55,
        },
    )

    print(f"Turkiye Pazari Senaryosu:")
    print(f"  Skorlar: {result['scores']}")
    print(f"  Toplam:  {result['total']}")
    print(f"  Guven:   %{result['confidence']}")
    print(f"  Oneri:   {result['recommendation']}")
    print()


if __name__ == "__main__":
    print("=" * 50)
    print("  Skorlama Algoritmasi Testleri")
    print("=" * 50)
    print()

    test_high_opportunity()
    test_low_opportunity()
    test_insufficient_data()
    test_turkey_market()

    print("=" * 50)
    print("  TUM TESTLER BASARILI!")
    print("=" * 50)
