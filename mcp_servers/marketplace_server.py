"""
Marketplace MCP Server

Amazon, AliExpress, eBay gibi marketplace'lerden urun verisi ceken MCP sunucusu.
httpx + BeautifulSoup ile web scraping yapar.
"""
import json
import re
import random
import asyncio
from datetime import datetime
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("marketplace-mcp")

# Amazon ulke domainleri
AMAZON_DOMAINS = {
    "US": "www.amazon.com",
    "DE": "www.amazon.de",
    "UK": "www.amazon.co.uk",
    "FR": "www.amazon.fr",
    "IT": "www.amazon.it",
    "ES": "www.amazon.es",
    "NL": "www.amazon.nl",
    "SE": "www.amazon.se",
    "PL": "www.amazon.pl",
    "JP": "www.amazon.co.jp",
    "CA": "www.amazon.ca",
    "AU": "www.amazon.com.au",
    "AE": "www.amazon.ae",
    "SA": "www.amazon.sa",
    "BR": "www.amazon.com.br",
    "MX": "www.amazon.com.mx",
    "IN": "www.amazon.in",
    "SG": "www.amazon.sg",
    "TR": "www.amazon.com.tr",
}

# Para birimi haritalamasi
COUNTRY_CURRENCY = {
    "US": "USD", "DE": "EUR", "UK": "GBP", "FR": "EUR", "IT": "EUR",
    "ES": "EUR", "NL": "EUR", "SE": "SEK", "PL": "PLN", "JP": "JPY",
    "CA": "CAD", "AU": "AUD", "AE": "AED", "SA": "SAR", "BR": "BRL",
    "MX": "MXN", "IN": "INR", "SG": "SGD", "TR": "TRY",
}

# Kur oranlari (USD bazli)
EXCHANGE_RATES = {
    "USD": 1.0, "EUR": 1.08, "GBP": 1.26, "TRY": 0.029, "JPY": 0.0067,
    "CAD": 0.74, "AUD": 0.65, "SEK": 0.096, "PLN": 0.25, "BRL": 0.19,
    "MXN": 0.058, "INR": 0.012, "AED": 0.27, "SAR": 0.27, "SGD": 0.74,
}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
]


def _get_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
        },
        follow_redirects=True,
        timeout=20,
    )


def _parse_price(text: str) -> float | None:
    """Fiyat metninden sayi cikar. Orn: '$4.99', '€3,99', '89,90 TL'"""
    if not text:
        return None
    cleaned = re.sub(r'[^\d.,]', '', text.strip())
    # Avrupa formati: 3,99 → 3.99
    if ',' in cleaned and '.' not in cleaned:
        cleaned = cleaned.replace(',', '.')
    # 1.234,56 → 1234.56
    elif ',' in cleaned and '.' in cleaned:
        cleaned = cleaned.replace('.', '').replace(',', '.')
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def _to_usd(price: float, currency: str) -> float:
    rate = EXCHANGE_RATES.get(currency, 1.0)
    return round(price * rate, 2)


# ══════════════════════════════════════
# AMAZON ARACLARI
# ══════════════════════════════════════


@mcp.tool()
async def search_amazon(query: str, country: str = "US", limit: int = 15) -> str:
    """
    Amazon'da urun ara. Fiyat, review sayisi, puan bilgilerini ceker.

    Args:
        query: Aranacak urun (orn: "bamboo toothbrush")
        country: Ulke kodu (US, DE, UK, FR, TR, JP vs.)
        limit: Maksimum sonuc sayisi (varsayilan: 15)

    Returns:
        JSON: Urun listesi + istatistikler (ortalama fiyat, satici sayisi vs.)
    """
    domain = AMAZON_DOMAINS.get(country.upper(), "www.amazon.com")
    currency = COUNTRY_CURRENCY.get(country.upper(), "USD")
    url = f"https://{domain}/s?k={quote_plus(query)}"

    try:
        async with _get_client() as client:
            resp = await client.get(url)

            if resp.status_code != 200:
                return json.dumps({
                    "error": f"Amazon {country} erisim hatasi: HTTP {resp.status_code}",
                    "country": country,
                    "query": query,
                })

            soup = BeautifulSoup(resp.text, "lxml")
            products = []

            # Arama sonuclarini parse et
            items = soup.select('div[data-component-type="s-search-result"]')[:limit]

            # Sayfada gercek para birimini tespit et
            page_text = resp.text
            detected_currency = currency
            for cur_code in ["TRY", "EUR", "GBP", "JPY", "CAD", "AUD", "USD"]:
                if cur_code in page_text[:5000]:
                    detected_currency = cur_code
                    break

            for item in items:
                product = {}

                # Baslik
                title_el = item.select_one("h2 a span") or item.select_one("h2 span")
                product["title"] = title_el.get_text(strip=True) if title_el else ""

                # Fiyat — birden fazla strateji
                price = None

                # Strateji 1: a-color-base icerisinde fiyat ara (TRY 1,546.77 gibi)
                for span in item.select("span.a-color-base"):
                    text = span.get_text(strip=True)
                    if any(c in text for c in ["TRY", "$", "€", "£", "¥"]) or re.match(r'[\d.,]+', text):
                        price = _parse_price(text)
                        if price and price > 0:
                            break

                # Strateji 2: a-price > a-offscreen
                if not price:
                    price_el = item.select_one("span.a-price span.a-offscreen")
                    if price_el:
                        price = _parse_price(price_el.get_text())

                # Strateji 3: a-price-whole + a-price-fraction
                if not price:
                    price_whole = item.select_one("span.a-price-whole")
                    price_frac = item.select_one("span.a-price-fraction")
                    if price_whole:
                        price_text = price_whole.get_text(strip=True)
                        if price_frac:
                            price_text += price_frac.get_text(strip=True)
                        price = _parse_price(price_text)

                # Strateji 4: Tum metindeki fiyat patterni
                if not price:
                    item_text = item.get_text()
                    price_match = re.search(r'(?:TRY|USD|\$|€|£)\s*([\d.,]+)', item_text)
                    if price_match:
                        price = _parse_price(price_match.group(1))

                product["price"] = price
                product["price_currency"] = detected_currency

                # Rating
                rating_el = item.select_one("span.a-icon-alt")
                if rating_el:
                    rating_text = rating_el.get_text()
                    match = re.search(r'([\d.,]+)', rating_text)
                    product["rating"] = float(match.group(1).replace(',', '.')) if match else None
                else:
                    product["rating"] = None

                # Review sayisi — birden fazla strateji
                review_count = 0
                # Strateji 1: s-underline-text
                review_el = item.select_one("span.s-underline-text") or item.select_one("span.a-size-mini.s-underline-text")
                if review_el:
                    review_text = review_el.get_text(strip=True)
                    review_text = re.sub(r'[().,\s]', '', review_text)
                    match = re.search(r'(\d+)', review_text)
                    if match:
                        review_count = int(match.group(1))
                # Strateji 2: aria-label icinde review
                if not review_count:
                    for el in item.select("[aria-label]"):
                        label = el.get("aria-label", "")
                        if "rating" in label.lower() or "star" in label.lower():
                            match = re.search(r'([\d,]+)\s*(?:rating|review|bewertung)', label, re.I)
                            if match:
                                review_count = int(match.group(1).replace(',', ''))
                product["review_count"] = review_count

                # ASIN
                product["asin"] = item.get("data-asin", "")

                if product["title"]:
                    products.append(product)

            # detected_currency'yi guncelle
            currency = detected_currency

            # Istatistikler hesapla
            prices = [p["price"] for p in products if p.get("price")]
            reviews = [p["review_count"] for p in products if p.get("review_count")]
            ratings = [p["rating"] for p in products if p.get("rating")]

            stats = {
                "query": query,
                "country": country,
                "currency": currency,
                "product_count": len(products),
                "price_min": min(prices) if prices else 0,
                "price_max": max(prices) if prices else 0,
                "price_avg": round(sum(prices) / len(prices), 2) if prices else 0,
                "price_usd_avg": _to_usd(sum(prices) / len(prices), currency) if prices else 0,
                "avg_review_count": round(sum(reviews) / len(reviews)) if reviews else 0,
                "avg_rating": round(sum(ratings) / len(ratings), 1) if ratings else 0,
                "total_reviews": sum(reviews),
                "seller_count": len(products),
                "fetched_at": datetime.now().isoformat(),
            }

            return json.dumps({
                "stats": stats,
                "products": products[:limit],
            }, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "country": country,
            "query": query,
        })


@mcp.tool()
async def search_amazon_multi(query: str, countries: str = "US,DE,UK") -> str:
    """
    Birden fazla ulkede Amazon araması yap.

    Args:
        query: Aranacak urun
        countries: Virgul ile ayrilmis ulke kodlari (orn: "US,DE,UK,FR,TR")

    Returns:
        JSON: Her ulke icin sonuclar ve karsilastirma
    """
    country_list = [c.strip().upper() for c in countries.split(",")]
    results = {}

    for country in country_list:
        result = await search_amazon(query, country, limit=10)
        data = json.loads(result)
        results[country] = data.get("stats", data)
        await asyncio.sleep(2)  # Rate limiting

    # Karsilastirma tablosu
    comparison = []
    for country, stats in results.items():
        if "error" not in stats:
            comparison.append({
                "country": country,
                "price_avg": stats.get("price_avg", 0),
                "price_usd": stats.get("price_usd_avg", 0),
                "sellers": stats.get("seller_count", 0),
                "avg_reviews": stats.get("avg_review_count", 0),
                "avg_rating": stats.get("avg_rating", 0),
            })

    comparison.sort(key=lambda x: x.get("price_usd", 0), reverse=True)

    return json.dumps({
        "query": query,
        "countries": country_list,
        "results": results,
        "comparison": comparison,
        "fetched_at": datetime.now().isoformat(),
    }, ensure_ascii=False)


# ══════════════════════════════════════
# ALIEXPRESS ARACLARI
# ══════════════════════════════════════


@mcp.tool()
async def search_aliexpress(query: str, limit: int = 10) -> str:
    """
    AliExpress'te tedarik fiyati arastirmasi yap.

    Args:
        query: Aranacak urun (orn: "bamboo toothbrush wholesale")
        limit: Maksimum sonuc sayisi

    Returns:
        JSON: Tedarik fiyat araligi, MOQ, tedarikci sayisi
    """
    url = f"https://www.aliexpress.com/wholesale?SearchText={quote_plus(query)}"

    try:
        async with _get_client() as client:
            resp = await client.get(url)

            if resp.status_code != 200:
                return json.dumps({
                    "error": f"AliExpress erisim hatasi: HTTP {resp.status_code}",
                    "query": query,
                    "suggestion": "AliExpress bot korumasina takilmis olabilir. Playwright MCP ile tekrar deneyin.",
                })

            soup = BeautifulSoup(resp.text, "lxml")
            products = []

            # Fiyat bilgilerini cek
            price_elements = soup.select('[class*="price"]')
            for el in price_elements[:limit * 2]:
                text = el.get_text(strip=True)
                price = _parse_price(text)
                if price and 0.01 < price < 1000:
                    products.append({"price_usd": price})

            if not products:
                # Regex ile fiyat ara
                price_matches = re.findall(r'US\s*\$\s*([\d.]+)', resp.text)
                for pm in price_matches[:limit]:
                    try:
                        price = float(pm)
                        if 0.01 < price < 1000:
                            products.append({"price_usd": price})
                    except ValueError:
                        continue

            prices = [p["price_usd"] for p in products if p.get("price_usd")]

            return json.dumps({
                "query": query,
                "source": "aliexpress",
                "product_count": len(products),
                "supply_price_min": min(prices) if prices else 0,
                "supply_price_max": max(prices) if prices else 0,
                "supply_price_avg": round(sum(prices) / len(prices), 2) if prices else 0,
                "currency": "USD",
                "fetched_at": datetime.now().isoformat(),
            }, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "query": query,
        })


# ══════════════════════════════════════
# EBAY ARACLARI
# ══════════════════════════════════════


@mcp.tool()
async def search_ebay(query: str, country: str = "US", limit: int = 15) -> str:
    """
    eBay'de urun ara.

    Args:
        query: Aranacak urun
        country: Ulke kodu (US, UK, DE)
        limit: Maksimum sonuc sayisi

    Returns:
        JSON: Urun listesi + fiyat istatistikleri
    """
    ebay_domains = {
        "US": "www.ebay.com",
        "UK": "www.ebay.co.uk",
        "DE": "www.ebay.de",
        "FR": "www.ebay.fr",
        "IT": "www.ebay.it",
        "ES": "www.ebay.es",
        "AU": "www.ebay.com.au",
        "CA": "www.ebay.ca",
    }
    domain = ebay_domains.get(country.upper(), "www.ebay.com")
    currency = COUNTRY_CURRENCY.get(country.upper(), "USD")
    url = f"https://{domain}/sch/i.html?_nkw={quote_plus(query)}&_sop=12"  # sop=12: best match

    try:
        async with _get_client() as client:
            resp = await client.get(url)

            if resp.status_code != 200:
                return json.dumps({
                    "error": f"eBay {country} erisim hatasi: HTTP {resp.status_code}",
                    "country": country,
                    "query": query,
                })

            soup = BeautifulSoup(resp.text, "lxml")
            products = []

            items = soup.select("li.s-item")[:limit]

            for item in items:
                product = {}

                # Baslik
                title_el = item.select_one(".s-item__title span") or item.select_one(".s-item__title")
                product["title"] = title_el.get_text(strip=True) if title_el else ""

                # "Shop on eBay" gibi sahte sonuclari atla
                if not product["title"] or "shop on ebay" in product["title"].lower():
                    continue

                # Fiyat
                price_el = item.select_one(".s-item__price")
                if price_el:
                    product["price"] = _parse_price(price_el.get_text())
                else:
                    product["price"] = None

                # Satis bilgisi
                sold_el = item.select_one(".s-item__quantitySold") or item.select_one(".s-item__hotness")
                product["sold_info"] = sold_el.get_text(strip=True) if sold_el else ""

                if product["title"] and product.get("price"):
                    products.append(product)

            prices = [p["price"] for p in products if p.get("price")]

            return json.dumps({
                "query": query,
                "country": country,
                "platform": "ebay",
                "currency": currency,
                "product_count": len(products),
                "price_min": min(prices) if prices else 0,
                "price_max": max(prices) if prices else 0,
                "price_avg": round(sum(prices) / len(prices), 2) if prices else 0,
                "price_usd_avg": _to_usd(sum(prices) / len(prices), currency) if prices else 0,
                "listing_count": len(products),
                "products": products[:limit],
                "fetched_at": datetime.now().isoformat(),
            }, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "country": country,
            "query": query,
        })


# ══════════════════════════════════════
# TRENDYOL (Turkiye)
# ══════════════════════════════════════


@mcp.tool()
async def search_trendyol(query: str, limit: int = 15) -> str:
    """
    Trendyol'da urun ara (Turkiye pazari).

    Args:
        query: Aranacak urun (orn: "bambu dis fircasi")
        limit: Maksimum sonuc sayisi

    Returns:
        JSON: Urun listesi + TRY ve USD fiyat istatistikleri
    """
    url = f"https://www.trendyol.com/sr?q={quote_plus(query)}"

    try:
        async with _get_client() as client:
            client.headers["Accept-Language"] = "tr-TR,tr;q=0.9"
            resp = await client.get(url)

            if resp.status_code != 200:
                return json.dumps({
                    "error": f"Trendyol erisim hatasi: HTTP {resp.status_code}",
                    "query": query,
                })

            soup = BeautifulSoup(resp.text, "lxml")
            products = []

            # JSON-LD veya script icinden veri cek
            scripts = soup.find_all("script", type="application/json")
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and "products" in data:
                        for p in data["products"][:limit]:
                            products.append({
                                "title": p.get("name", ""),
                                "price": p.get("price", 0),
                                "rating": p.get("ratingScore", 0),
                            })
                except (json.JSONDecodeError, TypeError):
                    continue

            # Fallback: HTML'den fiyat cek
            if not products:
                price_elements = soup.select('[class*="prc-"]') or soup.select('[class*="price"]')
                for el in price_elements[:limit]:
                    text = el.get_text(strip=True)
                    price = _parse_price(text)
                    if price and price > 1:
                        products.append({"title": "", "price": price})

            prices = [p["price"] for p in products if p.get("price")]

            return json.dumps({
                "query": query,
                "country": "TR",
                "platform": "trendyol",
                "currency": "TRY",
                "product_count": len(products),
                "price_min": min(prices) if prices else 0,
                "price_max": max(prices) if prices else 0,
                "price_avg": round(sum(prices) / len(prices), 2) if prices else 0,
                "price_usd_avg": _to_usd(sum(prices) / len(prices), "TRY") if prices else 0,
                "listing_count": len(products),
                "products": products[:limit],
                "fetched_at": datetime.now().isoformat(),
            }, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "query": query,
        })


if __name__ == "__main__":
    mcp.run()
