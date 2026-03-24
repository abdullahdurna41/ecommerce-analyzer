"""
Google Trends MCP Server

Google Trends verilerine erisim saglayan MCP sunucusu.
pytrends kutuphanesini kullanir.
"""
import json
from datetime import datetime

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("google-trends-mcp")


def _get_pytrends():
    """pytrends baglantisi olustur."""
    from pytrends.request import TrendReq
    return TrendReq(hl="en-US", tz=360)


# Google Trends ulke kodlari (ISO → Trends format)
COUNTRY_MAP = {
    "US": "US", "DE": "DE", "UK": "GB", "FR": "FR", "IT": "IT",
    "ES": "ES", "NL": "NL", "SE": "SE", "PL": "PL", "TR": "TR",
    "JP": "JP", "CA": "CA", "AU": "AU", "AE": "AE", "SA": "SA",
    "BR": "BR", "MX": "MX", "IN": "IN", "KR": "KR", "SG": "SG",
}

TIMEFRAME_MAP = {
    "1m": "today 1-m",
    "3m": "today 3-m",
    "6m": "today 6-m",
    "12m": "today 12-m",
    "5y": "today 5-y",
}


@mcp.tool()
def get_trend(keyword: str, country: str = "US", period: str = "12m") -> str:
    """
    Belirli bir urun/anahtar kelime icin Google Trends verisini getir.

    Args:
        keyword: Aranacak urun/terim (orn: "bamboo toothbrush")
        country: Ulke kodu (orn: "DE", "US", "UK")
        period: Zaman araligi: "1m", "3m", "6m", "12m", "5y"

    Returns:
        JSON: trend degerleri, yon, yillik degisim
    """
    try:
        pytrends = _get_pytrends()
        geo = COUNTRY_MAP.get(country.upper(), country.upper())
        timeframe = TIMEFRAME_MAP.get(period, "today 12-m")

        pytrends.build_payload([keyword], cat=0, timeframe=timeframe, geo=geo)
        df = pytrends.interest_over_time()

        if df.empty:
            return json.dumps({
                "keyword": keyword,
                "country": country,
                "error": "Veri bulunamadi",
                "trend_value": 0,
                "trend_direction": "unknown",
            })

        values = df[keyword].tolist()
        current = values[-1] if values else 0
        avg_last_3 = sum(values[-3:]) / min(3, len(values)) if values else 0
        avg_first_3 = sum(values[:3]) / min(3, len(values)) if values else 0

        # Trend yonu hesapla
        if len(values) >= 6:
            first_half_avg = sum(values[: len(values) // 2]) / (len(values) // 2)
            second_half_avg = sum(values[len(values) // 2 :]) / (len(values) // 2)
            change_pct = (
                ((second_half_avg - first_half_avg) / first_half_avg * 100)
                if first_half_avg > 0
                else 0
            )
            if change_pct > 15:
                direction = "rising"
            elif change_pct < -15:
                direction = "declining"
            else:
                direction = "stable"
        else:
            direction = "stable"
            change_pct = 0

        # YoY degisim
        if len(values) >= 12:
            yoy = ((values[-1] - values[0]) / values[0] * 100) if values[0] > 0 else 0
        else:
            yoy = change_pct

        result = {
            "keyword": keyword,
            "country": country,
            "period": period,
            "trend_value": current,
            "trend_avg": round(sum(values) / len(values), 1),
            "trend_direction": direction,
            "trend_velocity": round(change_pct, 1),
            "yoy_change": round(yoy, 1),
            "values": values,
            "peak": max(values),
            "low": min(values),
            "data_points": len(values),
            "fetched_at": datetime.now().isoformat(),
        }
        return json.dumps(result)

    except Exception as e:
        return json.dumps({
            "keyword": keyword,
            "country": country,
            "error": str(e),
            "trend_value": 0,
            "trend_direction": "unknown",
        })


@mcp.tool()
def compare_trends(keywords: str, country: str = "US", period: str = "12m") -> str:
    """
    Birden fazla urunu Google Trends'te karsilastir.

    Args:
        keywords: Virgul ile ayrilmis anahtar kelimeler (max 5).
                  Orn: "bamboo toothbrush,electric toothbrush"
        country: Ulke kodu
        period: Zaman araligi
    """
    try:
        keyword_list = [k.strip() for k in keywords.split(",")][:5]
        pytrends = _get_pytrends()
        geo = COUNTRY_MAP.get(country.upper(), country.upper())
        timeframe = TIMEFRAME_MAP.get(period, "today 12-m")

        pytrends.build_payload(keyword_list, cat=0, timeframe=timeframe, geo=geo)
        df = pytrends.interest_over_time()

        if df.empty:
            return json.dumps({"error": "Veri bulunamadi", "keywords": keyword_list})

        comparison = {}
        for kw in keyword_list:
            if kw in df.columns:
                vals = df[kw].tolist()
                comparison[kw] = {
                    "current": vals[-1] if vals else 0,
                    "average": round(sum(vals) / len(vals), 1) if vals else 0,
                    "peak": max(vals) if vals else 0,
                }

        # En populer urunu bul
        winner = max(comparison, key=lambda k: comparison[k]["average"]) if comparison else ""

        return json.dumps({
            "country": country,
            "period": period,
            "comparison": comparison,
            "winner": winner,
            "fetched_at": datetime.now().isoformat(),
        })

    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def rising_queries(keyword: str, country: str = "US") -> str:
    """
    Verilen anahtar kelimeyle ilgili yukselen arama terimlerini getir.
    Yeni nis firsatlarini kesfetmek icin kullanilir.

    Args:
        keyword: Ana anahtar kelime
        country: Ulke kodu
    """
    try:
        pytrends = _get_pytrends()
        geo = COUNTRY_MAP.get(country.upper(), country.upper())

        pytrends.build_payload([keyword], cat=0, timeframe="today 12-m", geo=geo)
        related = pytrends.related_queries()

        result = {"keyword": keyword, "country": country, "rising": [], "top": []}

        if keyword in related:
            rising_df = related[keyword].get("rising")
            if rising_df is not None and not rising_df.empty:
                result["rising"] = rising_df.head(10).to_dict("records")

            top_df = related[keyword].get("top")
            if top_df is not None and not top_df.empty:
                result["top"] = top_df.head(10).to_dict("records")

        return json.dumps(result)

    except Exception as e:
        return json.dumps({"error": str(e), "keyword": keyword})


@mcp.tool()
def trending_searches(country: str = "US") -> str:
    """
    Belirli bir ulkede su an trend olan aramalari getir.
    Genel pazar trendlerini anlamak icin kullanilir.
    """
    try:
        pytrends = _get_pytrends()
        geo = COUNTRY_MAP.get(country.upper(), country.upper()).lower()
        df = pytrends.trending_searches(pn=geo)

        searches = df[0].tolist()[:20] if not df.empty else []
        return json.dumps({
            "country": country,
            "trending": searches,
            "fetched_at": datetime.now().isoformat(),
        })

    except Exception as e:
        return json.dumps({"error": str(e), "country": country})


if __name__ == "__main__":
    mcp.run()
