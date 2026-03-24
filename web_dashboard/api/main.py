"""
E-Ticaret Pazar Analiz Sistemi — Web Dashboard API
FastAPI backend + statik HTML frontend
"""
import json
import sqlite3
import os
import sys

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel

# Proje kokunu path'e ekle
PROJECT_DIR = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, PROJECT_DIR)

DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(PROJECT_DIR, "data", "ecommerce.db"))

app = FastAPI(title="E-Ticaret Pazar Analiz Sistemi", version="1.0")

# Statik dosyalar
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ── Ana Sayfa ──

@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = os.path.join(FRONTEND_DIR, "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


# ── Urun API'leri ──

@app.get("/api/products")
async def list_products():
    conn = get_db()
    try:
        products = conn.execute("""
            SELECT p.*,
                   (SELECT COUNT(*) FROM market_snapshots WHERE product_id = p.id) as snapshot_count,
                   (SELECT COUNT(*) FROM opportunity_scores WHERE product_id = p.id) as score_count,
                   (SELECT MAX(total_score) FROM opportunity_scores WHERE product_id = p.id) as best_score,
                   (SELECT country_code FROM opportunity_scores WHERE product_id = p.id ORDER BY total_score DESC LIMIT 1) as best_country
            FROM products p
            ORDER BY p.last_scanned_at DESC
        """).fetchall()
        return [dict(p) for p in products]
    finally:
        conn.close()


@app.get("/api/products/{product_id}")
async def get_product(product_id: int):
    conn = get_db()
    try:
        product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not product:
            raise HTTPException(status_code=404, detail="Urun bulunamadi")
        return dict(product)
    finally:
        conn.close()


# ── Skor API'leri ──

@app.get("/api/products/{product_id}/scores")
async def get_scores(product_id: int):
    conn = get_db()
    try:
        scores = conn.execute("""
            SELECT os.*, cp.country_name, cp.country_name_tr,
                   cp.gdp_per_capita, cp.ecommerce_penetration
            FROM opportunity_scores os
            LEFT JOIN country_profiles cp ON os.country_code = cp.country_code
            WHERE os.product_id = ?
            ORDER BY os.calculated_at DESC, os.total_score DESC
        """, (product_id,)).fetchall()

        # En son hesaplanan skorlari al (her ulke icin)
        latest = {}
        for s in scores:
            s_dict = dict(s)
            key = s_dict["country_code"]
            if key not in latest:
                latest[key] = s_dict

        result = sorted(latest.values(), key=lambda x: x["total_score"], reverse=True)
        return result
    finally:
        conn.close()


# ── Trend API'leri ──

@app.get("/api/products/{product_id}/trends")
async def get_trends(product_id: int):
    conn = get_db()
    try:
        trends = conn.execute("""
            SELECT td.*, cp.country_name_tr
            FROM trend_data td
            LEFT JOIN country_profiles cp ON td.country_code = cp.country_code
            WHERE td.product_id = ?
            ORDER BY td.recorded_at DESC
        """, (product_id,)).fetchall()

        # Her ulke icin en son trend
        latest = {}
        for t in trends:
            t_dict = dict(t)
            key = t_dict["country_code"]
            if key not in latest:
                latest[key] = t_dict

        return list(latest.values())
    finally:
        conn.close()


# ── Pazar Verisi API'leri ──

@app.get("/api/products/{product_id}/markets")
async def get_markets(product_id: int):
    conn = get_db()
    try:
        markets = conn.execute("""
            SELECT ms.*, cp.country_name_tr
            FROM market_snapshots ms
            LEFT JOIN country_profiles cp ON ms.country_code = cp.country_code
            WHERE ms.product_id = ?
            ORDER BY ms.scanned_at DESC
        """, (product_id,)).fetchall()

        # Her ulke+platform icin en son veri
        latest = {}
        for m in markets:
            m_dict = dict(m)
            key = f"{m_dict['country_code']}_{m_dict['platform']}"
            if key not in latest:
                latest[key] = m_dict

        return list(latest.values())
    finally:
        conn.close()


# ── Rapor API'leri ──

@app.get("/api/products/{product_id}/reports")
async def get_reports(product_id: int):
    conn = get_db()
    try:
        reports = conn.execute("""
            SELECT * FROM reports
            WHERE product_id = ?
            ORDER BY created_at DESC
        """, (product_id,)).fetchall()
        return [dict(r) for r in reports]
    finally:
        conn.close()


@app.get("/api/reports/{report_id}")
async def get_report(report_id: int):
    conn = get_db()
    try:
        report = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not report:
            raise HTTPException(status_code=404, detail="Rapor bulunamadi")
        return dict(report)
    finally:
        conn.close()


# ── Ulke API'leri ──

@app.get("/api/countries")
async def list_countries():
    conn = get_db()
    try:
        countries = conn.execute("""
            SELECT * FROM country_profiles
            ORDER BY gdp_per_capita DESC
        """).fetchall()
        return [dict(c) for c in countries]
    finally:
        conn.close()


# ── Dashboard Ozet API ──

@app.get("/api/dashboard")
async def dashboard_summary():
    conn = get_db()
    try:
        stats = {
            "total_products": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
            "total_snapshots": conn.execute("SELECT COUNT(*) FROM market_snapshots").fetchone()[0],
            "total_scores": conn.execute("SELECT COUNT(*) FROM opportunity_scores").fetchone()[0],
            "total_reports": conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0],
            "total_countries": conn.execute("SELECT COUNT(*) FROM country_profiles").fetchone()[0],
        }

        # En yuksek firsatlar
        top_opportunities = conn.execute("""
            SELECT os.total_score, os.country_code, os.ai_recommendation,
                   p.name as product_name, cp.country_name_tr
            FROM opportunity_scores os
            JOIN products p ON os.product_id = p.id
            LEFT JOIN country_profiles cp ON os.country_code = cp.country_code
            ORDER BY os.total_score DESC
            LIMIT 10
        """).fetchall()
        stats["top_opportunities"] = [dict(t) for t in top_opportunities]

        return stats
    finally:
        conn.close()


# ── Kesif API'leri ──

@app.get("/api/discovery/top")
async def discovery_top():
    """Tum urunleri en iyi firsat skoruna gore siralar."""
    conn = get_db()
    try:
        products = conn.execute("""
            SELECT p.id, p.name, p.name_en, p.category, p.subcategory,
                   p.supply_price_min, p.supply_price_max, p.supply_source,
                   p.first_scanned_at, p.status,
                   COUNT(DISTINCT os.country_code) as country_count,
                   MAX(os.total_score) as best_score,
                   (SELECT country_code FROM opportunity_scores
                    WHERE product_id = p.id ORDER BY total_score DESC LIMIT 1) as best_country,
                   (SELECT ai_recommendation FROM opportunity_scores
                    WHERE product_id = p.id ORDER BY total_score DESC LIMIT 1) as recommendation,
                   AVG(os.total_score) as avg_score,
                   (SELECT COUNT(*) FROM market_snapshots WHERE product_id = p.id) as market_count,
                   (SELECT COUNT(*) FROM trend_data WHERE product_id = p.id) as trend_count
            FROM products p
            LEFT JOIN opportunity_scores os ON os.product_id = p.id
            GROUP BY p.id
            HAVING best_score IS NOT NULL
            ORDER BY best_score DESC
        """).fetchall()
        return [dict(p) for p in products]
    finally:
        conn.close()


@app.get("/api/discovery/compare")
async def discovery_compare():
    """Tum urunlerin ulke bazli skor karsilastirmasi."""
    conn = get_db()
    try:
        scores = conn.execute("""
            SELECT os.product_id, p.name, p.name_en,
                   os.country_code, cp.country_name_tr,
                   os.total_score, os.demand_score, os.competition_score,
                   os.profit_margin_score, os.trend_score,
                   os.ai_recommendation
            FROM opportunity_scores os
            JOIN products p ON os.product_id = p.id
            LEFT JOIN country_profiles cp ON os.country_code = cp.country_code
            ORDER BY os.total_score DESC
        """).fetchall()
        return [dict(s) for s in scores]
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
