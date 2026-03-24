"""
Database MCP Server

SQLite veritabanina erisim saglayan MCP sunucusu.
Urun kaydetme, pazar verisi kaydetme, sorgulama araclari sunar.
"""
import json
import sqlite3
import os
from datetime import datetime

from mcp.server.fastmcp import FastMCP

DB_PATH = os.getenv("DATABASE_PATH", "./data/ecommerce.db")

mcp = FastMCP("database-mcp")


def _get_db() -> sqlite3.Connection:
    """Veritabani baglantisi olustur."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _init_db():
    """Veritabanini ilk kez olustur (schema.sql yoksa)."""
    if not os.path.exists(DB_PATH):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = _get_db()
    schema_path = os.path.join(os.path.dirname(__file__), "..", "database", "schema.sql")
    if os.path.exists(schema_path):
        with open(schema_path) as f:
            conn.executescript(f.read())
        # Seed data
        seed_path = os.path.join(os.path.dirname(__file__), "..", "database", "seed_countries.sql")
        if os.path.exists(seed_path):
            with open(seed_path) as f:
                conn.executescript(f.read())
    conn.close()


# Sunucu baslarken DB'yi hazirla
_init_db()


# ── Urun Araclari ──


@mcp.tool()
def save_product(
    name: str,
    name_en: str = "",
    category: str = "",
    subcategory: str = "",
    keywords: str = "[]",
    supply_price_min: float = 0,
    supply_price_max: float = 0,
    supply_source: str = "",
    moq: int = 0,
) -> str:
    """Yeni urun kaydet veya mevcut urunu guncelle. keywords JSON array olmali."""
    conn = _get_db()
    try:
        # Ayni isimde urun var mi kontrol et
        existing = conn.execute(
            "SELECT id FROM products WHERE name = ? OR name_en = ?",
            (name, name_en),
        ).fetchone()

        if existing:
            conn.execute(
                """UPDATE products SET
                    name_en = COALESCE(NULLIF(?, ''), name_en),
                    category = COALESCE(NULLIF(?, ''), category),
                    subcategory = COALESCE(NULLIF(?, ''), subcategory),
                    keywords = COALESCE(NULLIF(?, '[]'), keywords),
                    supply_price_min = CASE WHEN ? > 0 THEN ? ELSE supply_price_min END,
                    supply_price_max = CASE WHEN ? > 0 THEN ? ELSE supply_price_max END,
                    supply_source = COALESCE(NULLIF(?, ''), supply_source),
                    moq = CASE WHEN ? > 0 THEN ? ELSE moq END,
                    last_scanned_at = ?,
                    scan_count = scan_count + 1
                WHERE id = ?""",
                (
                    name_en, category, subcategory, keywords,
                    supply_price_min, supply_price_min,
                    supply_price_max, supply_price_max,
                    supply_source,
                    moq, moq,
                    datetime.now().isoformat(),
                    existing["id"],
                ),
            )
            conn.commit()
            return json.dumps({"status": "updated", "product_id": existing["id"]})
        else:
            cursor = conn.execute(
                """INSERT INTO products
                (name, name_en, category, subcategory, keywords,
                 supply_price_min, supply_price_max, supply_source, moq,
                 last_scanned_at, scan_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                (
                    name, name_en, category, subcategory, keywords,
                    supply_price_min, supply_price_max, supply_source, moq,
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
            return json.dumps({"status": "created", "product_id": cursor.lastrowid})
    finally:
        conn.close()


@mcp.tool()
def get_product(product_id: int) -> str:
    """Urun bilgisini getir."""
    conn = _get_db()
    try:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row:
            return json.dumps(dict(row))
        return json.dumps({"error": "Urun bulunamadi"})
    finally:
        conn.close()


@mcp.tool()
def list_products(status: str = "active", limit: int = 50) -> str:
    """Urunleri listele. status: active, archived, watchlist"""
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM products WHERE status = ? ORDER BY last_scanned_at DESC LIMIT ?",
            (status, limit),
        ).fetchall()
        return json.dumps([dict(r) for r in rows])
    finally:
        conn.close()


# ── Pazar Verisi Araclari ──


@mcp.tool()
def save_market_snapshot(
    product_id: int,
    country_code: str,
    platform: str,
    price_min: float = 0,
    price_max: float = 0,
    price_avg: float = 0,
    price_currency: str = "USD",
    price_usd: float = 0,
    seller_count: int = 0,
    listing_count: int = 0,
    avg_review_count: int = 0,
    avg_rating: float = 0,
    top_seller_share: float = 0,
    bsr: int = 0,
    estimated_monthly_sales: int = 0,
) -> str:
    """Pazar verisini kaydet (bir urun icin belirli ulke ve platform)."""
    conn = _get_db()
    try:
        cursor = conn.execute(
            """INSERT INTO market_snapshots
            (product_id, country_code, platform,
             price_min, price_max, price_avg, price_currency, price_usd,
             seller_count, listing_count, avg_review_count, avg_rating,
             top_seller_share, bsr, estimated_monthly_sales)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                product_id, country_code, platform,
                price_min, price_max, price_avg, price_currency, price_usd,
                seller_count, listing_count, avg_review_count, avg_rating,
                top_seller_share, bsr, estimated_monthly_sales,
            ),
        )
        conn.commit()
        return json.dumps({"status": "saved", "snapshot_id": cursor.lastrowid})
    finally:
        conn.close()


@mcp.tool()
def get_market_data(product_id: int, country_code: str = "") -> str:
    """Urunun pazar verilerini getir. country_code bos ise tum ulkeler."""
    conn = _get_db()
    try:
        if country_code:
            rows = conn.execute(
                """SELECT * FROM market_snapshots
                WHERE product_id = ? AND country_code = ?
                ORDER BY scanned_at DESC LIMIT 10""",
                (product_id, country_code),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT * FROM market_snapshots
                WHERE product_id = ?
                ORDER BY scanned_at DESC LIMIT 50""",
                (product_id,),
            ).fetchall()
        return json.dumps([dict(r) for r in rows])
    finally:
        conn.close()


# ── Trend Araclari ──


@mcp.tool()
def save_trend(
    product_id: int,
    country_code: str,
    trend_value: int,
    trend_period: str,
    trend_direction: str = "stable",
    trend_velocity: float = 0,
    yoy_change: float = 0,
) -> str:
    """Trend verisini kaydet."""
    conn = _get_db()
    try:
        cursor = conn.execute(
            """INSERT INTO trend_data
            (product_id, country_code, trend_value, trend_period,
             trend_direction, trend_velocity, yoy_change)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (product_id, country_code, trend_value, trend_period,
             trend_direction, trend_velocity, yoy_change),
        )
        conn.commit()
        return json.dumps({"status": "saved", "trend_id": cursor.lastrowid})
    finally:
        conn.close()


# ── Skor Araclari ──


@mcp.tool()
def save_score(
    product_id: int,
    country_code: str,
    demand_score: float,
    competition_score: float,
    profit_margin_score: float,
    trend_score: float,
    market_access_score: float,
    total_score: float,
    confidence_level: float,
    ai_summary: str = "",
    ai_recommendation: str = "",
) -> str:
    """Firsat skorunu kaydet."""
    conn = _get_db()
    try:
        cursor = conn.execute(
            """INSERT INTO opportunity_scores
            (product_id, country_code,
             demand_score, competition_score, profit_margin_score,
             trend_score, market_access_score,
             total_score, confidence_level,
             ai_summary, ai_recommendation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                product_id, country_code,
                demand_score, competition_score, profit_margin_score,
                trend_score, market_access_score,
                total_score, confidence_level,
                ai_summary, ai_recommendation,
            ),
        )
        conn.commit()
        return json.dumps({"status": "saved", "score_id": cursor.lastrowid})
    finally:
        conn.close()


@mcp.tool()
def get_opportunity_ranking(product_id: int, min_score: float = 0) -> str:
    """Urun icin ulke firsat siralamasini getir (en yuksek skor once)."""
    conn = _get_db()
    try:
        rows = conn.execute(
            """SELECT os.*, cp.country_name_tr
            FROM opportunity_scores os
            LEFT JOIN country_profiles cp ON os.country_code = cp.country_code
            WHERE os.product_id = ? AND os.total_score >= ?
            ORDER BY os.total_score DESC""",
            (product_id, min_score),
        ).fetchall()
        return json.dumps([dict(r) for r in rows])
    finally:
        conn.close()


# ── Ulke Profili Araclari ──


@mcp.tool()
def get_country_profile(country_code: str) -> str:
    """Ulke profilini getir."""
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT * FROM country_profiles WHERE country_code = ?",
            (country_code,),
        ).fetchone()
        if row:
            return json.dumps(dict(row))
        return json.dumps({"error": "Ulke bulunamadi"})
    finally:
        conn.close()


@mcp.tool()
def list_countries() -> str:
    """Tum ulke profillerini listele."""
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT country_code, country_name, country_name_tr, gdp_per_capita, ecommerce_penetration FROM country_profiles ORDER BY gdp_per_capita DESC"
        ).fetchall()
        return json.dumps([dict(r) for r in rows])
    finally:
        conn.close()


# ── Genel Sorgu ──


@mcp.tool()
def query_data(sql: str) -> str:
    """Read-only SQL sorgusu calistir. Sadece SELECT ifadeleri kabul edilir."""
    if not sql.strip().upper().startswith("SELECT"):
        return json.dumps({"error": "Sadece SELECT sorgulari kabul edilir"})
    conn = _get_db()
    try:
        rows = conn.execute(sql).fetchall()
        return json.dumps([dict(r) for r in rows])
    except Exception as e:
        return json.dumps({"error": str(e)})
    finally:
        conn.close()


# ── Rapor Araclari ──


@mcp.tool()
def save_report(
    product_id: int,
    report_type: str,
    title: str,
    content: str,
    data_snapshot: str = "{}",
) -> str:
    """AI tarafindan olusturulan raporu kaydet."""
    conn = _get_db()
    try:
        cursor = conn.execute(
            """INSERT INTO reports (product_id, report_type, title, content, data_snapshot)
            VALUES (?, ?, ?, ?, ?)""",
            (product_id, report_type, title, content, data_snapshot),
        )
        conn.commit()
        return json.dumps({"status": "saved", "report_id": cursor.lastrowid})
    finally:
        conn.close()


if __name__ == "__main__":
    mcp.run()
