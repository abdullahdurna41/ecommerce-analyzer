"""
Database MCP Server — Bagimsiz Test

MCP sunucusunu direkt Python modulu olarak test eder.
"""
import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["DATABASE_PATH"] = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce.db")

# MCP tool fonksiyonlarini direkt import et
from mcp_servers.database_server import (
    save_product,
    get_product,
    list_products,
    save_market_snapshot,
    get_market_data,
    save_trend,
    save_score,
    get_opportunity_ranking,
    get_country_profile,
    list_countries,
    query_data,
    save_report,
)


def test_product_crud():
    """Urun kaydet, oku, listele."""
    print("TEST: Urun CRUD")

    # Kaydet
    result = save_product(
        name="Bambu Dis Fircasi",
        name_en="Bamboo Toothbrush",
        category="Kisisel Bakim",
        subcategory="Agiz Bakimi",
        keywords='["bamboo", "toothbrush", "eco"]',
        supply_price_min=0.25,
        supply_price_max=0.60,
        supply_source="AliExpress",
        moq=100,
    )
    data = json.loads(result)
    product_id = data["product_id"]
    print(f"  Kayit: {data['status']}, ID: {product_id}")
    assert data["status"] in ("created", "updated")

    # Oku
    result = get_product(product_id)
    product = json.loads(result)
    print(f"  Oku: {product['name']} ({product['name_en']})")
    assert product["name"] == "Bambu Dis Fircasi"

    # Listele
    result = list_products()
    products = json.loads(result)
    print(f"  Liste: {len(products)} urun")
    assert len(products) >= 1

    print("  GECTI!\n")
    return product_id


def test_market_snapshot(product_id: int):
    """Pazar verisi kaydet ve oku."""
    print("TEST: Pazar Verisi")

    markets = [
        {"country": "DE", "platform": "amazon", "price_avg": 4.99, "price_usd": 5.39,
         "seller_count": 120, "avg_review_count": 342, "bsr": 1500},
        {"country": "US", "platform": "amazon", "price_avg": 5.99, "price_usd": 5.99,
         "seller_count": 450, "avg_review_count": 890, "bsr": 3200},
        {"country": "UK", "platform": "amazon", "price_avg": 4.49, "price_usd": 5.66,
         "seller_count": 85, "avg_review_count": 210, "bsr": 980},
        {"country": "TR", "platform": "trendyol", "price_avg": 89.90, "price_usd": 2.61,
         "seller_count": 35, "avg_review_count": 45, "bsr": 500},
    ]

    for m in markets:
        result = save_market_snapshot(
            product_id=product_id,
            country_code=m["country"],
            platform=m["platform"],
            price_avg=m["price_avg"],
            price_usd=m["price_usd"],
            price_currency="USD",
            seller_count=m["seller_count"],
            avg_review_count=m["avg_review_count"],
            bsr=m["bsr"],
        )
        data = json.loads(result)
        print(f"  {m['country']}/{m['platform']}: kayit #{data['snapshot_id']}")

    # Oku
    result = get_market_data(product_id)
    snapshots = json.loads(result)
    print(f"  Toplam: {len(snapshots)} snapshot")
    assert len(snapshots) == 4

    # Ulke filtresi
    result = get_market_data(product_id, "DE")
    de_data = json.loads(result)
    print(f"  DE filtresi: {len(de_data)} kayit")
    assert len(de_data) == 1

    print("  GECTI!\n")


def test_trend(product_id: int):
    """Trend verisi kaydet."""
    print("TEST: Trend Verisi")

    trends = [
        {"country": "DE", "value": 72, "direction": "rising", "yoy": 28.5},
        {"country": "US", "value": 45, "direction": "stable", "yoy": 5.0},
        {"country": "UK", "value": 58, "direction": "rising", "yoy": 18.0},
        {"country": "TR", "value": 55, "direction": "rising", "yoy": 22.0},
    ]

    for t in trends:
        result = save_trend(
            product_id=product_id,
            country_code=t["country"],
            trend_value=t["value"],
            trend_period="2026-03",
            trend_direction=t["direction"],
            yoy_change=t["yoy"],
        )
        data = json.loads(result)
        print(f"  {t['country']}: trend={t['value']}, yon={t['direction']}")

    print("  GECTI!\n")


def test_scoring(product_id: int):
    """Skor kaydet ve siralama getir."""
    print("TEST: Skorlama")

    scores = [
        {"country": "DE", "total": 8.2, "demand": 8.5, "competition": 7.2,
         "profit": 8.8, "trend": 9.0, "access": 8.1, "rec": "strong_opportunity"},
        {"country": "UK", "total": 7.5, "demand": 7.1, "competition": 7.8,
         "profit": 8.0, "trend": 7.5, "access": 7.6, "rec": "good_opportunity"},
        {"country": "US", "total": 5.8, "demand": 6.5, "competition": 4.0,
         "profit": 7.0, "trend": 5.5, "access": 6.2, "rec": "moderate"},
        {"country": "TR", "total": 7.0, "demand": 6.0, "competition": 8.5,
         "profit": 5.5, "trend": 7.0, "access": 7.8, "rec": "good_opportunity"},
    ]

    for s in scores:
        save_score(
            product_id=product_id,
            country_code=s["country"],
            demand_score=s["demand"],
            competition_score=s["competition"],
            profit_margin_score=s["profit"],
            trend_score=s["trend"],
            market_access_score=s["access"],
            total_score=s["total"],
            confidence_level=100,
            ai_recommendation=s["rec"],
        )
        print(f"  {s['country']}: skor={s['total']}, oneri={s['rec']}")

    # Siralama
    result = get_opportunity_ranking(product_id, min_score=5.0)
    ranking = json.loads(result)
    print(f"\n  Siralama (skor >= 5.0):")
    for i, r in enumerate(ranking, 1):
        country_name = r.get("country_name_tr", r["country_code"])
        print(f"    {i}. {country_name}: {r['total_score']}/10 ({r['ai_recommendation']})")

    assert ranking[0]["country_code"] == "DE"  # En yuksek skor
    assert len(ranking) == 4

    print("  GECTI!\n")


def test_country_profiles():
    """Ulke profilleri kontrol."""
    print("TEST: Ulke Profilleri")

    result = list_countries()
    countries = json.loads(result)
    print(f"  Toplam: {len(countries)} ulke")
    assert len(countries) == 20

    result = get_country_profile("DE")
    de = json.loads(result)
    print(f"  Almanya: GDP=${de['gdp_per_capita']}, e-com=%{de['ecommerce_penetration']}")
    assert de["country_name_tr"] == "Almanya"

    result = get_country_profile("TR")
    tr = json.loads(result)
    print(f"  Turkiye: GDP=${tr['gdp_per_capita']}, kargo={tr['avg_shipping_days']} gun")

    print("  GECTI!\n")


def test_report(product_id: int):
    """Rapor kaydet."""
    print("TEST: Rapor")

    result = save_report(
        product_id=product_id,
        report_type="full_analysis",
        title="Bambu Dis Fircasi — Pazar Analiz Raporu",
        content="Test rapor icerigi...",
        data_snapshot='{"test": true}',
    )
    data = json.loads(result)
    print(f"  Rapor kayit: #{data['report_id']}")
    assert data["status"] == "saved"

    print("  GECTI!\n")


def test_query():
    """Genel SQL sorgusu."""
    print("TEST: Genel Sorgu")

    result = query_data("SELECT p.name, os.total_score, os.country_code FROM products p JOIN opportunity_scores os ON p.id = os.product_id ORDER BY os.total_score DESC")
    rows = json.loads(result)
    print(f"  Sorgu sonucu: {len(rows)} satir")
    for r in rows:
        print(f"    {r['name']} | {r['country_code']} | {r['total_score']}")

    # Guvenlik: INSERT reddedilmeli
    result = query_data("INSERT INTO products (name) VALUES ('hack')")
    data = json.loads(result)
    assert "error" in data
    print(f"  INSERT engellendi: {data['error']}")

    print("  GECTI!\n")


if __name__ == "__main__":
    print("=" * 55)
    print("  Database MCP Server — Entegrasyon Testleri")
    print("=" * 55)
    print()

    test_country_profiles()
    product_id = test_product_crud()
    test_market_snapshot(product_id)
    test_trend(product_id)
    test_scoring(product_id)
    test_report(product_id)
    test_query()

    print("=" * 55)
    print("  TUM TESTLER BASARILI!")
    print("=" * 55)
