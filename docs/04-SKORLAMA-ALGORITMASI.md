# Skorlama Algoritmasi

## Genel Bakis

Firsat Skoru, bir urunun belirli bir ulke pazarindaki potansiyelini 1-10 arasi olcer.

```
FIRSAT_SKORU = (Talep x 0.30) + (Dusuk_Rekabet x 0.25) +
               (Kar_Marji x 0.25) + (Trend x 0.12) +
               (Pazar_Erisim x 0.08)
```

## Agirliklar

| Metrik | Agirlik | Neden |
|--------|---------|-------|
| Talep | %30 | En onemli — talep yoksa satis yok |
| Rekabet (ters) | %25 | Dusuk rekabet = kolay giris |
| Kar Marji | %25 | Para kazanmak icin yeterli marj |
| Trend | %12 | Yukselen trend = gelecek potansiyeli |
| Pazar Erisimi | %8 | Lojistik kolayligi |

## Alt Skor Hesaplamalari

### 1. Talep Skoru (1-10)

**Bilesenler:**
- Google Trends degeri (0-100) → agirlik: %40
- BSR (Best Seller Rank) → agirlik: %30
- Ortalama review sayisi → agirlik: %30

**Google Trends → Skor donusumu:**
```
trend_value / 10 → 1-10 arasi (min 1, max 10)
Ornek: trend=72 → skor=7.2
```

**BSR → Skor donusumu:**
```
BSR <= 500     → 10
BSR <= 1000    → 9
BSR <= 2500    → 8
BSR <= 5000    → 7
BSR <= 10000   → 6
BSR <= 25000   → 5
BSR <= 50000   → 4
BSR <= 100000  → 3
BSR > 100000   → 2
```

**Review Sayisi → Skor donusumu:**
```
reviews >= 1000 → 10
reviews >= 500  → 8
reviews >= 200  → 7
reviews >= 100  → 6
reviews >= 50   → 5
reviews >= 20   → 4
reviews < 20    → 2
```

### 2. Rekabet Skoru (1-10, dusuk rekabet = yuksek skor)

**Bilesenler:**
- Satici sayisi (az = iyi) → agirlik: %40
- Ort. review sayisi (az = giris kolay) → agirlik: %30
- Pazar yogunlasmasi (yuksek = kotu) → agirlik: %30

**Satici Sayisi → Skor (ters):**
```
sellers <= 10    → 10
sellers <= 25    → 9
sellers <= 50    → 8
sellers <= 100   → 7
sellers <= 200   → 6
sellers <= 500   → 4
sellers <= 1000  → 3
sellers > 1000   → 1
```

**Top 3 Satici Payi → Skor:**
```
share >= 80% → 2  (tekelci pazar, girmesi zor)
share >= 60% → 4
share >= 40% → 6
share >= 20% → 8
share < 20%  → 10 (daginik pazar = firsat)
```

### 3. Kar Marji Skoru (1-10)

**Formul:**
```
Net Kar Marji = (Satis Fiyati - Toplam Maliyet) / Satis Fiyati

Toplam Maliyet:
  + Tedarik fiyati (AliExpress avg)
  + Kargo maliyeti (ulkeye gore)
  + Platform komisyonu (%15 avg)
  + Gumruk vergisi (ulkeye gore)
  + Pazarlama maliyeti (%10 avg)
```

**Marj → Skor donusumu:**
```
marj >= %60 → 10  (harika)
marj >= %50 → 9
marj >= %45 → 8
marj >= %40 → 7
marj >= %35 → 6
marj >= %30 → 5   (minimum hedef)
marj >= %25 → 4
marj >= %20 → 3
marj >= %15 → 2
marj < %15  → 1   (karsiz)
```

### 4. Trend Skoru (1-10)

**Bilesenler:**
- Trend yonu (rising/stable/declining) → baz puan
- YoY (yildan yila) degisim → bonus/penalti

```
Baz puanlar:
  rising   → 8
  stable   → 5
  declining → 2

YoY bonus/penalti:
  YoY > %50  → +2 (max 10)
  YoY > %20  → +1
  YoY < -%20 → -1
  YoY < -%50 → -2 (min 1)
```

### 5. Pazar Erisim Skoru (1-10)

**Bilesenler:**
- Kargo suresi (Turkiye'den) → agirlik: %50
- E-ticaret penetrasyonu → agirlik: %50

**Kargo Suresi → Skor:**
```
<= 5 gun   → 10
<= 10 gun  → 8
<= 15 gun  → 6
<= 25 gun  → 4
> 25 gun   → 2
```

**E-ticaret Penetrasyonu → Skor:**
```
penetrasyon / 10 → 1-10 arasi
Ornek: %85 → 8.5
```

## Guvenilirlik Seviyesi

Veri kalitesine gore %0-100 arasi:

```
5 faktor kontrol edilir (her biri %20):
  1. Fiyat verisi var mi?
  2. Satici sayisi var mi?
  3. BSR verisi var mi?
  4. Trend verisi var mi?
  5. Review verisi var mi?

Ornek: 4/5 faktor mevcut → %80 guvenilirlik
```

## Oneri Matrisi

| Skor | Guvenilirlik | Oneri |
|------|-------------|-------|
| >= 8.0 | >= 40% | strong_opportunity — Hemen gir |
| >= 6.5 | >= 40% | good_opportunity — Iyi firsat |
| >= 5.0 | >= 40% | moderate — Orta, detay incele |
| >= 3.5 | >= 40% | weak — Dusuk potansiyel |
| < 3.5 | >= 40% | avoid — Girme |
| herhangi | < 40% | insufficient_data — Yetersiz veri |

## Kalibrasyon Notlari

- Agirliklar Faz 5'te gercek satis verileriyle kalibre edilecek
- Ulke bazli agirlik ozellestirmesi planlanmakta
- Mevsimsellik faktoru ileride eklenecek
