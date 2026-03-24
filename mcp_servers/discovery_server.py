"""
E-Ticaret Urun Kesif MCP Sunucusu

Amazon Bestsellers, Movers & Shakers, New Releases,
Trendyol Cok Satanlar, AliExpress Trending listelerini tarar.
Firsat urunlerini otomatik kesfeder.
"""
import json
import asyncio
import random
import re
from datetime import datetime
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from fastmcp import FastMCP

mcp = FastMCP("discovery-mcp")

# ── HTTP Setup ──

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
]

AMAZON_DOMAINS = {
    "US": "com",
    "UK": "co.uk",
    "DE": "de",
    "FR": "fr",
    "IT": "it",
    "ES": "es",
    "TR": "com.tr",
    "JP": "co.jp",
    "CA": "ca",
    "AU": "com.au",
}

AMAZON_CATEGORIES = {
    "kitchen": "kitchen",
    "beauty": "beauty",
    "sports": "sporting-goods",
    "pet": "pet-supplies",
    "baby": "baby-products",
    "health": "hpc",
    "garden": "lawn-garden",
    "tools": "hi",
    "office": "office-products",
    "toys": "toys-and-games",
    "electronics": "electronics",
    "home": "home-garden",
    "fashion": "fashion",
    "automotive": "automotive",
}

AMAZON_CATEGORIES_TR = {
    "kitchen": "Mutfak",
    "beauty": "Guzellik",
    "sports": "Spor",
    "pet": "Evcil Hayvan",
    "baby": "Bebek",
    "health": "Saglik",
    "garden": "Bahce",
    "tools": "Alet",
    "office": "Ofis",
    "toys": "Oyuncak",
    "electronics": "Elektronik",
    "home": "Ev",
    "fashion": "Moda",
    "automotive": "Otomotiv",
}

TRENDYOL_CATEGORIES = {
    "kadin": "kadin",
    "erkek": "erkek",
    "cocuk": "cocuk",
    "ev": "ev-yasam",
    "elektronik": "elektronik",
    "kozmetik": "kozmetik",
    "ayakkabi": "ayakkabi",
    "spor": "spor-outdoor",
    "supermarket": "supermarket",
}


async def _fetch_page(url: str, headers: dict = None) -> Optional[str]:
    """Fetch a page with retry logic."""
    if headers is None:
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
        }

    async with httpx.AsyncClient(
        timeout=20,
        follow_redirects=True,
        verify=False,
    ) as client:
        for attempt in range(3):
            try:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    return resp.text
                elif resp.status_code == 503:
                    await asyncio.sleep(2 + attempt)
                    continue
            except Exception:
                if attempt < 2:
                    await asyncio.sleep(2)
                    continue
                return None
    return None


# ── Amazon Bestseller Parsers ──

def _parse_amazon_bestseller_page(html: str, country_code: str) -> list[dict]:
    """Parse Amazon bestseller / movers / new-releases page."""
    soup = BeautifulSoup(html, "html.parser")
    products = []

    # Strategy 1: Modern p13n grid (2024-2025)
    items = soup.select("div[id^='p13n-asin-index-']")

    # Strategy 2: zg-item-immersion
    if not items:
        items = soup.select("div.zg-item-immersion")

    # Strategy 3: _cDEzb grid
    if not items:
        items = soup.select("div._cDEzb_grid-column_2hIsc")

    # Strategy 4: data-asin elements
    if not items:
        items = soup.select("div[data-asin]")
        items = [i for i in items if i.get("data-asin", "").strip()]

    for item in items[:30]:
        try:
            product = _extract_bestseller_item(item, country_code)
            if product and product.get("name"):
                products.append(product)
        except Exception:
            continue

    # Fallback: link-based parsing
    if not products:
        products = _parse_bestseller_link_fallback(soup, country_code)

    return products


def _extract_bestseller_item(item, country_code: str) -> Optional[dict]:
    """Extract product data from a bestseller grid item."""
    product = {
        "source": "amazon_bestseller",
        "country_code": country_code,
        "discovered_at": datetime.now().isoformat(),
    }

    # Rank
    rank_el = item.select_one("span.zg-bdg-text")
    if rank_el:
        rank_text = rank_el.get_text(strip=True).replace("#", "").replace(".", "")
        try:
            product["rank"] = int(rank_text)
        except ValueError:
            product["rank"] = 0

    # ASIN from link or data attribute
    asin = item.get("data-asin", "")
    if not asin:
        link_el = item.select_one("a[href*='/dp/']")
        if link_el:
            href = link_el.get("href", "")
            m = re.search(r"/dp/([A-Z0-9]{10})", href)
            if m:
                asin = m.group(1)
    product["asin"] = asin

    # Product name — multiple fallback selectors
    name_el = (
        item.select_one("div._cDEzb_p13n-sc-css-line-clamp-3_g3dy1")
        or item.select_one("div._cDEzb_p13n-sc-css-line-clamp-4_2q2cc")
        or item.select_one("a.a-link-normal span div")
        or item.select_one("span.zg-text-center-align")
        or item.select_one("div.p13n-sc-truncate")
        or item.select_one("a.a-link-normal[title]")
    )
    if name_el:
        name = name_el.get("title") or name_el.get_text(strip=True)
        product["name"] = name[:200]
    elif asin:
        # Try to get name from any link with this ASIN
        link = item.select_one(f"a[href*='{asin}']")
        if link:
            product["name"] = (link.get("title") or link.get_text(strip=True))[:200]

    # Price
    price_el = (
        item.select_one("span.p13n-sc-price")
        or item.select_one("span._cDEzb_p13n-sc-price_3mJ9Z")
        or item.select_one("span.a-price span.a-offscreen")
    )
    if price_el:
        price_text = price_el.get_text(strip=True)
        # Detect currency from text
        detected_currency = "USD"
        if "TL" in price_text or "TRY" in price_text or "₺" in price_text:
            detected_currency = "TRY"
        elif "€" in price_text or "EUR" in price_text:
            detected_currency = "EUR"
        elif "£" in price_text or "GBP" in price_text:
            detected_currency = "GBP"
        product["price_currency"] = detected_currency

        # Parse price — handle "1,193.12" (en) and "1.193,12" (de/tr) formats
        cleaned = re.sub(r"[^\d.,]", "", price_text)
        if cleaned:
            # If format is "1,193.12" (comma as thousands sep)
            if "," in cleaned and "." in cleaned:
                if cleaned.rindex(",") < cleaned.rindex("."):
                    cleaned = cleaned.replace(",", "")
                else:
                    cleaned = cleaned.replace(".", "").replace(",", ".")
            elif "," in cleaned and "." not in cleaned:
                # Could be "1,50" (decimal) or "1,500" (thousands)
                parts = cleaned.split(",")
                if len(parts[-1]) == 2:
                    cleaned = cleaned.replace(",", ".")
                else:
                    cleaned = cleaned.replace(",", "")
            try:
                price_val = float(cleaned)
                # Convert to USD
                fx = {"TRY": 38.0, "EUR": 0.92, "GBP": 0.79, "JPY": 155.0, "CAD": 1.37, "AUD": 1.55}
                rate = fx.get(detected_currency, 1.0)
                product["price"] = round(price_val / rate, 2)
                product["price_local"] = price_val
            except ValueError:
                pass

    # Rating
    rating_el = item.select_one("span.a-icon-alt")
    if rating_el:
        m = re.search(r"([\d.,]+)", rating_el.get_text(strip=True))
        if m:
            try:
                product["rating"] = float(m.group(1).replace(",", "."))
            except ValueError:
                pass

    # Review count
    review_el = item.select_one("span.a-size-small")
    if review_el:
        review_text = review_el.get_text(strip=True).replace(",", "").replace(".", "")
        m = re.search(r"(\d+)", review_text)
        if m:
            product["review_count"] = int(m.group(1))

    return product if product.get("name") else None


def _parse_bestseller_link_fallback(soup, country_code: str) -> list[dict]:
    """Fallback: extract products from /dp/ links on the page."""
    products = []
    seen_asins = set()
    rank = 1

    for link in soup.select("a[href*='/dp/']"):
        href = link.get("href", "")
        m = re.search(r"/dp/([A-Z0-9]{10})", href)
        if not m:
            continue
        asin = m.group(1)
        if asin in seen_asins:
            continue
        seen_asins.add(asin)

        name = link.get("title") or link.get_text(strip=True)
        if not name or len(name) < 5:
            parent = link.find_parent("div")
            if parent:
                el = parent.select_one("span.a-text-normal, span.a-size-base")
                if el:
                    name = el.get_text(strip=True)

        if name and len(name) >= 5:
            products.append({
                "source": "amazon_bestseller",
                "country_code": country_code,
                "rank": rank,
                "name": name[:200],
                "asin": asin,
                "discovered_at": datetime.now().isoformat(),
            })
            rank += 1
            if rank > 30:
                break

    return products


# ── Trendyol Parser ──

def _parse_trendyol_page(html: str) -> list[dict]:
    """Parse Trendyol bestseller / category page."""
    soup = BeautifulSoup(html, "html.parser")
    products = []

    items = soup.select("div.p-card-wrppr")
    for i, item in enumerate(items[:30], 1):
        try:
            name_el = item.select_one("span.prdct-desc-cntnr-name") or item.select_one("h3.product-desc-sub-text")
            brand_el = item.select_one("span.prdct-desc-cntnr-ttl") or item.select_one("h3.product-desc-sub-text-brand")
            price_el = item.select_one("div.prc-box-dscntd") or item.select_one("div.prc-box-sllng")
            rating_el = item.select_one("span.rating-score")
            review_el = item.select_one("span.ratingCount")

            name = name_el.get_text(strip=True) if name_el else ""
            brand = brand_el.get_text(strip=True) if brand_el else ""

            price = 0
            if price_el:
                price_text = price_el.get_text(strip=True).replace("TL", "").strip()
                m = re.search(r"[\d.,]+", price_text)
                if m:
                    try:
                        price = float(m.group().replace(".", "").replace(",", "."))
                    except ValueError:
                        pass

            rating = 0
            if rating_el:
                try:
                    rating = float(rating_el.get_text(strip=True).replace(",", "."))
                except ValueError:
                    pass

            review_count = 0
            if review_el:
                m = re.search(r"\d+", review_el.get_text(strip=True))
                if m:
                    review_count = int(m.group())

            if name:
                products.append({
                    "source": "trendyol",
                    "country_code": "TR",
                    "rank": i,
                    "name": f"{brand} {name}".strip()[:200],
                    "price": price,
                    "price_currency": "TRY",
                    "rating": rating,
                    "review_count": review_count,
                    "discovered_at": datetime.now().isoformat(),
                })
        except Exception:
            continue

    return products


# ── AliExpress Parser ──

def _parse_aliexpress_page(html: str) -> list[dict]:
    """Parse AliExpress trending / category page."""
    soup = BeautifulSoup(html, "html.parser")
    products = []

    items = (
        soup.select("div.search-card-item")
        or soup.select("div.product-snippet_ProductSnippet")
        or soup.select("a[href*='/item/']")
    )

    seen = set()
    rank = 1
    for item in items:
        try:
            name_el = (
                item.select_one("h1.multi--titleText--nXeOvyr")
                or item.select_one("h3")
                or item.select_one("a.search-card-item-title-link")
            )
            price_el = (
                item.select_one("div.multi--price-sale--U-S0jtj")
                or item.select_one("span.search-card-item-price-value")
                or item.select_one("div.multi--price-original--1zEQo")
            )

            name = ""
            if name_el:
                name = name_el.get("title") or name_el.get_text(strip=True)
            if not name:
                name = item.get("title", "") or item.get_text(strip=True)[:200]

            if not name or len(name) < 5 or name in seen:
                continue
            seen.add(name)

            price = 0
            if price_el:
                m = re.search(r"[\d.,]+", price_el.get_text(strip=True))
                if m:
                    try:
                        price = float(m.group().replace(",", "."))
                    except ValueError:
                        pass

            products.append({
                "source": "aliexpress",
                "country_code": "CN",
                "rank": rank,
                "name": name[:200],
                "price": price,
                "price_currency": "USD",
                "discovered_at": datetime.now().isoformat(),
            })
            rank += 1
            if rank > 30:
                break
        except Exception:
            continue

    return products


# ── Quick Opportunity Scoring ──

def _quick_score(product: dict) -> float:
    """Hizli firsat skorlamasi — derin analiz oncesi on eleme icin."""
    score = 5.0

    review_count = product.get("review_count", 0)
    rating = product.get("rating", 0)
    price = product.get("price", 0)
    rank = product.get("rank", 50)

    # Review sweet spot: talep var ama doygun degil
    if 50 <= review_count <= 500:
        score += 1.5
    elif 500 < review_count <= 2000:
        score += 0.5
    elif review_count > 5000:
        score -= 1.0
    elif 10 <= review_count < 50:
        score += 0.8

    # Rating
    if 3.5 <= rating < 4.3:
        score += 1.0  # Iyilestirme firsati
    elif rating >= 4.3:
        score += 0.5

    # Private label icin ideal fiyat araligi
    if 10 <= price <= 50:
        score += 1.0
    elif 5 <= price < 10:
        score += 0.5
    elif price > 100:
        score -= 0.5
    elif 0 < price < 5:
        score -= 1.0

    # Rank bonusu
    if rank <= 5:
        score += 1.5
    elif rank <= 15:
        score += 1.0
    elif rank <= 30:
        score += 0.5

    return round(min(max(score, 0), 10), 1)


# ══════════════════════════════════════
#  MCP TOOLS
# ══════════════════════════════════════

@mcp.tool()
async def scan_amazon_bestsellers(
    category: str = "kitchen",
    country_code: str = "US",
) -> str:
    """
    Amazon Best Sellers listesini tarar.
    Kategorideki en cok satan urunleri doner.

    Args:
        category: Kategori (kitchen, beauty, sports, pet, baby, health, garden, tools, office, toys, electronics, home)
        country_code: Ulke kodu (US, UK, DE, FR, IT, ES, TR)
    """
    domain = AMAZON_DOMAINS.get(country_code, "com")
    cat_path = AMAZON_CATEGORIES.get(category, category)
    url = f"https://www.amazon.{domain}/gp/bestsellers/{cat_path}/"

    html = await _fetch_page(url)
    if not html:
        return json.dumps({"error": f"Sayfa yuklenemedi: {url}", "products": []})

    products = _parse_amazon_bestseller_page(html, country_code)
    for p in products:
        p["category"] = category
        p["opportunity_score"] = _quick_score(p)

    products.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)

    return json.dumps({
        "source": "amazon_bestsellers",
        "category": category,
        "category_tr": AMAZON_CATEGORIES_TR.get(category, category),
        "country_code": country_code,
        "url": url,
        "product_count": len(products),
        "products": products,
    }, ensure_ascii=False)


@mcp.tool()
async def scan_amazon_movers(
    category: str = "kitchen",
    country_code: str = "US",
) -> str:
    """
    Amazon Movers & Shakers listesini tarar.
    Satis siralamasi en hizli yukselen urunleri doner — yeni firsatlar icin ideal.

    Args:
        category: Kategori (kitchen, beauty, sports, pet, baby, health, garden, home)
        country_code: Ulke kodu (US, UK, DE)
    """
    domain = AMAZON_DOMAINS.get(country_code, "com")
    cat_path = AMAZON_CATEGORIES.get(category, category)
    url = f"https://www.amazon.{domain}/gp/movers-and-shakers/{cat_path}/"

    html = await _fetch_page(url)
    if not html:
        return json.dumps({"error": f"Sayfa yuklenemedi: {url}", "products": []})

    products = _parse_amazon_bestseller_page(html, country_code)
    for p in products:
        p["source"] = "amazon_movers"
        p["category"] = category
        p["opportunity_score"] = _quick_score(p) + 1.0  # Mover bonusu

    products.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)

    return json.dumps({
        "source": "amazon_movers_shakers",
        "category": category,
        "category_tr": AMAZON_CATEGORIES_TR.get(category, category),
        "country_code": country_code,
        "url": url,
        "product_count": len(products),
        "products": products,
    }, ensure_ascii=False)


@mcp.tool()
async def scan_amazon_new_releases(
    category: str = "kitchen",
    country_code: str = "US",
) -> str:
    """
    Amazon New Releases listesini tarar.
    Yeni cikan ve hizla populerlesen urunleri doner.

    Args:
        category: Kategori
        country_code: Ulke kodu
    """
    domain = AMAZON_DOMAINS.get(country_code, "com")
    cat_path = AMAZON_CATEGORIES.get(category, category)
    url = f"https://www.amazon.{domain}/gp/new-releases/{cat_path}/"

    html = await _fetch_page(url)
    if not html:
        return json.dumps({"error": f"Sayfa yuklenemedi: {url}", "products": []})

    products = _parse_amazon_bestseller_page(html, country_code)
    for p in products:
        p["source"] = "amazon_new_release"
        p["category"] = category
        p["opportunity_score"] = _quick_score(p) + 0.5

    products.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)

    return json.dumps({
        "source": "amazon_new_releases",
        "category": category,
        "category_tr": AMAZON_CATEGORIES_TR.get(category, category),
        "country_code": country_code,
        "url": url,
        "product_count": len(products),
        "products": products,
    }, ensure_ascii=False)


@mcp.tool()
async def scan_trendyol_bestsellers(
    category: str = "ev",
) -> str:
    """
    Trendyol'da cok satan urunleri tarar.
    Turkiye pazarindaki trend urunleri bulur.

    Args:
        category: Kategori (kadin, erkek, cocuk, ev, elektronik, kozmetik, ayakkabi, spor, supermarket)
    """
    cat_path = TRENDYOL_CATEGORIES.get(category, category)
    url = f"https://www.trendyol.com/{cat_path}?sst=BEST_SELLER"

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "tr-TR,tr;q=0.9",
    }

    html = await _fetch_page(url, headers)
    if not html:
        return json.dumps({"error": f"Sayfa yuklenemedi: {url}", "products": []})

    products = _parse_trendyol_page(html)
    for p in products:
        p["opportunity_score"] = _quick_score(p)

    products.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)

    return json.dumps({
        "source": "trendyol_bestsellers",
        "category": category,
        "country_code": "TR",
        "url": url,
        "product_count": len(products),
        "products": products,
    }, ensure_ascii=False)


@mcp.tool()
async def scan_aliexpress_trending(
    category: str = "home",
) -> str:
    """
    AliExpress'te trend olan urunleri tarar.
    Tedarik tarafindaki populer urunleri bulur (dusuk maliyetli).

    Args:
        category: Kategori (home, beauty, electronics, sports, toys, fashion, kitchen, pet, baby)
    """
    ali_categories = {
        "home": "15", "beauty": "66", "electronics": "44",
        "sports": "18", "toys": "26", "fashion": "3",
        "kitchen": "15", "pet": "100007517", "baby": "1501",
    }

    cat_id = ali_categories.get(category, "15")
    url = f"https://www.aliexpress.com/category/{cat_id}.html"

    html = await _fetch_page(url)
    if not html:
        return json.dumps({
            "error": "AliExpress sayfasi yuklenemedi (bot korumasi olabilir)",
            "products": [],
        })

    products = _parse_aliexpress_page(html)
    for p in products:
        p["category"] = category
        p["opportunity_score"] = _quick_score(p)

    return json.dumps({
        "source": "aliexpress_trending",
        "category": category,
        "url": url,
        "product_count": len(products),
        "products": products,
    }, ensure_ascii=False)


@mcp.tool()
async def discover_niches(
    categories: str = "kitchen,beauty,sports,pet,health",
    countries: str = "US,DE,UK",
) -> str:
    """
    Birden fazla kategori ve ulkede otomatik tarama yaparak firsat nisleri kesfeder.
    Her kategori-ulke kombinasyonunda bestseller listesini tarar,
    urunleri hizli skorlama ile degerlendirir ve en iyi firsatlari doner.

    Args:
        categories: Virgul ile ayrilmis kategoriler (kitchen,beauty,sports,pet,baby,health,garden,home)
        countries: Virgul ile ayrilmis ulke kodlari (US,DE,UK,FR)
    """
    cat_list = [c.strip() for c in categories.split(",")]
    country_list = [c.strip() for c in countries.split(",")]

    all_products = []
    scan_results = []

    for country in country_list:
        for category in cat_list:
            domain = AMAZON_DOMAINS.get(country, "com")
            cat_path = AMAZON_CATEGORIES.get(category, category)
            url = f"https://www.amazon.{domain}/gp/bestsellers/{cat_path}/"

            html = await _fetch_page(url)
            found = 0
            if html:
                products = _parse_amazon_bestseller_page(html, country)
                for p in products:
                    p["category"] = category
                    p["opportunity_score"] = _quick_score(p)
                all_products.extend(products)
                found = len(products)

            scan_results.append({
                "country": country,
                "category": category,
                "category_tr": AMAZON_CATEGORIES_TR.get(category, category),
                "products_found": found,
            })

            await asyncio.sleep(1.5)

    # En iyi 20 firsat
    all_products.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)
    top_products = all_products[:20]

    # Kategori bazli istatistik
    category_stats = {}
    for p in all_products:
        cat = p.get("category", "unknown")
        if cat not in category_stats:
            category_stats[cat] = {"count": 0, "total_score": 0}
        category_stats[cat]["count"] += 1
        category_stats[cat]["total_score"] += p.get("opportunity_score", 0)

    for cat in category_stats:
        cnt = category_stats[cat]["count"]
        if cnt > 0:
            category_stats[cat]["avg_score"] = round(category_stats[cat]["total_score"] / cnt, 2)
        del category_stats[cat]["total_score"]

    return json.dumps({
        "scan_summary": {
            "categories_scanned": len(cat_list),
            "countries_scanned": len(country_list),
            "total_products_found": len(all_products),
            "scan_details": scan_results,
        },
        "category_analysis": category_stats,
        "top_opportunities": top_products,
    }, ensure_ascii=False)


@mcp.tool()
async def evaluate_for_private_label(
    product_name: str,
    retail_price: float,
    review_count: int = 0,
    rating: float = 0,
    bsr: int = 0,
    category: str = "",
    estimated_supply_price: float = 0,
) -> str:
    """
    Bir urunun private label / e-ticaret firsati potansiyelini hizlica degerlendirir.
    Derin analiz oncesi on eleme icin kullanilir.

    Args:
        product_name: Urun adi
        retail_price: Perakende satis fiyati (USD)
        review_count: Ortalama review sayisi
        rating: Ortalama yildiz puani
        bsr: Best Seller Rank
        category: Kategori
        estimated_supply_price: Tahmini tedarik fiyati (USD)
    """
    evaluation = {
        "product_name": product_name,
        "category": category,
        "verdict": "analyze",
        "reasons": [],
        "scores": {},
    }

    # Kar marji kontrolu
    if estimated_supply_price > 0:
        margin = (retail_price - estimated_supply_price) / retail_price * 100
        evaluation["scores"]["margin_pct"] = round(margin, 1)
        if margin >= 60:
            evaluation["reasons"].append(f"Yuksek kar marji: %{margin:.0f}")
            evaluation["scores"]["margin"] = 9
        elif margin >= 40:
            evaluation["reasons"].append(f"Iyi kar marji: %{margin:.0f}")
            evaluation["scores"]["margin"] = 7
        elif margin >= 20:
            evaluation["reasons"].append(f"Dusuk kar marji: %{margin:.0f}")
            evaluation["scores"]["margin"] = 4
        else:
            evaluation["reasons"].append(f"Kar marji cok dusuk: %{margin:.0f}")
            evaluation["scores"]["margin"] = 1
            evaluation["verdict"] = "skip"

    # Rekabet kontrolu
    if review_count > 0:
        if review_count < 100:
            evaluation["reasons"].append(f"Dusuk rekabet ({review_count} review)")
            evaluation["scores"]["competition"] = 9
        elif review_count < 500:
            evaluation["reasons"].append(f"Orta rekabet ({review_count} review)")
            evaluation["scores"]["competition"] = 7
        elif review_count < 2000:
            evaluation["reasons"].append(f"Yuksek rekabet ({review_count} review)")
            evaluation["scores"]["competition"] = 4
        else:
            evaluation["reasons"].append(f"Cok yogun rekabet ({review_count} review)")
            evaluation["scores"]["competition"] = 2

    # Talep (BSR)
    if bsr > 0:
        if bsr <= 1000:
            evaluation["reasons"].append(f"Cok yuksek talep (BSR: {bsr})")
            evaluation["scores"]["demand"] = 9
        elif bsr <= 5000:
            evaluation["reasons"].append(f"Yuksek talep (BSR: {bsr})")
            evaluation["scores"]["demand"] = 7
        elif bsr <= 20000:
            evaluation["reasons"].append(f"Orta talep (BSR: {bsr})")
            evaluation["scores"]["demand"] = 5
        else:
            evaluation["reasons"].append(f"Dusuk talep (BSR: {bsr})")
            evaluation["scores"]["demand"] = 3

    # Kalite / iyilestirme firsati
    if 0 < rating < 3.5:
        evaluation["reasons"].append("Kalite sorunu var — iyilestirme firsati!")
        evaluation["scores"]["improvement"] = 8
    elif rating >= 4.5:
        evaluation["reasons"].append("Cok yuksek kalite beklentisi")
        evaluation["scores"]["improvement"] = 4

    # Fiyat araligi
    if retail_price < 5:
        evaluation["reasons"].append("Fiyat cok dusuk, PL icin uygun degil")
        evaluation["verdict"] = "skip"
    elif 10 <= retail_price <= 50:
        evaluation["reasons"].append("Ideal PL fiyat araligi ($10-50)")
    elif retail_price > 100:
        evaluation["reasons"].append("Yuksek fiyat — daha fazla sermaye gerekir")

    # Genel sonuc
    scores = evaluation["scores"]
    if scores:
        avg = sum(scores.values()) / len(scores)
        evaluation["overall_score"] = round(avg, 1)
        if avg >= 7:
            evaluation["verdict"] = "strong_candidate"
        elif avg >= 5:
            evaluation["verdict"] = "analyze"
        else:
            evaluation["verdict"] = "skip"

    return json.dumps(evaluation, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
