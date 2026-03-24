"""
Uctan Uca Pipeline Testi

Google Trends'ten canli veri ceker, skorlar, DB'ye kaydeder.
Agent SDK gerektirmez — dogrudan modulleri kullanir.
"""
import sys
import os
import json
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["DATABASE_PATH"] = os.path.join(os.path.dirname(__file__), "..", "data", "ecommerce.db")

from mcp_servers.database_server import (
    save_product, get_product, save_market_snapshot,
    save_trend, save_score, get_opportunity_ranking,
    get_country_profile, save_report,
)
from mcp_servers.google_trends_server import get_trend
from scoring.opportunity_scorer import OpportunityScorer


def run_pipeline(product_name: str, product_name_en: str, countries: list[str]):
    """Uctan uca analiz pipeline'i."""

    print(f"\n{'='*60}")
    print(f"  E-Ticaret Pazar Analizi: {product_name}")
    print(f"{'='*60}\n")

    # ── ADIM 1: Urunu kaydet ──
    print("[1/5] Urun kaydediliyor...")
    result = json.loads(save_product(
        name=product_name,
        name_en=product_name_en,
        category="Test",
        supply_price_min=0.25,
        supply_price_max=0.60,
        supply_source="AliExpress",
        moq=100,
    ))
    product_id = result["product_id"]
    product = json.loads(get_product(product_id))
    print(f"  Urun #{product_id}: {product['name']}\n")

    # ── ADIM 2: Google Trends verisi cek ──
    print("[2/5] Google Trends taranıyor...")
    trend_results = {}
    for country in countries:
        raw = json.loads(get_trend(product_name_en, country, "12m"))
        trend_results[country] = raw

        # DB'ye kaydet
        save_trend(
            product_id=product_id,
            country_code=country,
            trend_value=raw.get("trend_value", 0),
            trend_period="2026-03",
            trend_direction=raw.get("trend_direction", "stable"),
            trend_velocity=raw.get("trend_velocity", 0),
            yoy_change=raw.get("yoy_change", 0),
        )

        val = raw.get("trend_value", 0)
        direction = raw.get("trend_direction", "?")
        arrow = {"rising": "↗", "stable": "→", "declining": "↘"}.get(direction, "?")
        bar = "█" * (val // 10) + "░" * (10 - val // 10)
        print(f"  {country}: {bar} {val:>3}/100 {arrow}")
        time.sleep(1)

    # ── ADIM 3: Simule pazar verisi ──
    print(f"\n[3/5] Pazar verileri kaydediliyor (simule)...")
    simulated_markets = {
        "US": {"price_usd": 5.99, "sellers": 450, "reviews": 890, "bsr": 3200, "platform": "amazon"},
        "DE": {"price_usd": 5.39, "sellers": 120, "reviews": 342, "bsr": 1500, "platform": "amazon"},
        "UK": {"price_usd": 5.66, "sellers": 85, "reviews": 210, "bsr": 980, "platform": "amazon"},
        "FR": {"price_usd": 4.86, "sellers": 65, "reviews": 95, "bsr": 2800, "platform": "amazon"},
        "TR": {"price_usd": 2.61, "sellers": 35, "reviews": 45, "bsr": 500, "platform": "trendyol"},
    }

    market_data = {}
    for country in countries:
        m = simulated_markets.get(country, {})
        if m:
            save_market_snapshot(
                product_id=product_id,
                country_code=country,
                platform=m["platform"],
                price_avg=m["price_usd"],
                price_usd=m["price_usd"],
                seller_count=m["sellers"],
                avg_review_count=m["reviews"],
                bsr=m["bsr"],
            )
            market_data[country] = {
                "price_usd": m["price_usd"],
                "seller_count": m["sellers"],
                "avg_review_count": m["reviews"],
                "bsr": m["bsr"],
                "top_seller_share": 30,
            }
            print(f"  {country}: ${m['price_usd']}, {m['sellers']} satıcı, BSR #{m['bsr']}")

    # ── ADIM 4: Skorla ──
    print(f"\n[4/5] Firsat skorları hesaplaniyor...")
    scorer = OpportunityScorer()
    all_scores = []

    for country in countries:
        cp = json.loads(get_country_profile(country))
        if "error" in cp:
            print(f"  {country}: ulke profili bulunamadi, atlandi")
            continue

        md = market_data.get(country, {})
        td = trend_results.get(country, {})

        score_result = scorer.calculate(
            product={"supply_price_min": 0.25, "supply_price_max": 0.60, "weight_kg": 0.03},
            market_data=md,
            trend_data=td,
            country=cp,
        )

        # DB'ye kaydet
        save_score(
            product_id=product_id,
            country_code=country,
            demand_score=score_result["scores"]["demand"],
            competition_score=score_result["scores"]["competition"],
            profit_margin_score=score_result["scores"]["profit_margin"],
            trend_score=score_result["scores"]["trend"],
            market_access_score=score_result["scores"]["market_access"],
            total_score=score_result["total"],
            confidence_level=score_result["confidence"],
            ai_recommendation=score_result["recommendation"],
        )

        all_scores.append({
            "country": country,
            "country_name": cp.get("country_name_tr", country),
            **score_result,
        })

    # Sirala
    all_scores.sort(key=lambda x: x["total"], reverse=True)

    print(f"\n  {'Ulke':<15} {'Toplam':>6} {'Talep':>6} {'Rek.':>6} {'Kar':>6} {'Trend':>6} {'Erisim':>6} {'Oneri'}")
    print(f"  {'-'*75}")
    for s in all_scores:
        sc = s["scores"]
        rec_icons = {
            "strong_opportunity": "★★★",
            "good_opportunity": "★★☆",
            "moderate": "★☆☆",
            "weak": "☆☆☆",
            "avoid": "✗",
            "insufficient_data": "?",
        }
        icon = rec_icons.get(s["recommendation"], "?")
        print(f"  {s['country_name']:<15} {s['total']:>6.2f} {sc['demand']:>6.2f} {sc['competition']:>6.2f} {sc['profit_margin']:>6.2f} {sc['trend']:>6.2f} {sc['market_access']:>6.2f} {icon} {s['recommendation']}")

    # ── ADIM 5: Rapor ──
    print(f"\n[5/5] Rapor olusturuluyor...")
    best = all_scores[0]
    report_content = f"""
PAZAR ANALIZ RAPORU: {product_name}
{'='*50}

EN IYI PAZAR: {best['country_name']} ({best['country']})
Toplam Skor: {best['total']}/10
Oneri: {best['recommendation']}

Alt Skorlar:
  Talep:       {best['scores']['demand']}/10
  Rekabet:     {best['scores']['competition']}/10
  Kar Marji:   {best['scores']['profit_margin']}/10
  Trend:       {best['scores']['trend']}/10
  Pazar Erisim:{best['scores']['market_access']}/10

ULKE SIRALAMASI:
"""
    for i, s in enumerate(all_scores, 1):
        report_content += f"  {i}. {s['country_name']}: {s['total']}/10 ({s['recommendation']})\n"

    save_report(
        product_id=product_id,
        report_type="full_analysis",
        title=f"{product_name} — Pazar Analiz Raporu",
        content=report_content,
        data_snapshot=json.dumps({"scores": [{
            "country": s["country"],
            "total": s["total"],
            "recommendation": s["recommendation"],
        } for s in all_scores]}),
    )

    print(report_content)

    # ── DOGRULAMA ──
    print("\n[Dogrulama] DB siralama kontrolu...")
    ranking = json.loads(get_opportunity_ranking(product_id, min_score=0))
    print(f"  DB'deki siralama: {len(ranking)} ulke")
    for r in ranking:
        print(f"    {r.get('country_name_tr', r['country_code'])}: {r['total_score']}")

    print(f"\n{'='*60}")
    print(f"  PIPELINE TAMAMLANDI!")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    run_pipeline(
        product_name="Bambu Dis Fircasi",
        product_name_en="bamboo toothbrush",
        countries=["US", "DE", "UK", "FR", "TR"],
    )
