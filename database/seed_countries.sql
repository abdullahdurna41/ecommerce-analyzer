-- ============================================
-- Ulke Profilleri Seed Data
-- Kaynak: World Bank, Statista, manual research
-- Son guncelleme: 2026-03
-- ============================================

INSERT OR REPLACE INTO country_profiles VALUES
-- code, name, name_tr, gdp_pc, pop, internet%, ecom%, ecom_size_B, ship_cost, ship_days, customs%, vat%, platforms, payments, language, eco_score, updated
('US', 'United States', 'Amerika', 76300, 335000000, 92, 85, 1100, 8.5, 12, 3, 0, '["amazon","ebay","walmart"]', '["credit_card","paypal","apple_pay"]', 'en', 6, '2026-03-01'),
('DE', 'Germany', 'Almanya', 51200, 84000000, 93, 82, 120, 6.5, 8, 4, 19, '["amazon","ebay","otto"]', '["credit_card","paypal","klarna"]', 'de', 9, '2026-03-01'),
('UK', 'United Kingdom', 'Ingiltere', 46500, 67000000, 95, 87, 150, 7.0, 9, 2.5, 20, '["amazon","ebay","argos"]', '["credit_card","paypal","klarna"]', 'en', 7, '2026-03-01'),
('FR', 'France', 'Fransa', 44700, 68000000, 92, 76, 80, 6.5, 8, 4, 20, '["amazon","cdiscount","fnac"]', '["credit_card","paypal"]', 'fr', 7, '2026-03-01'),
('IT', 'Italy', 'Italya', 36600, 59000000, 87, 65, 50, 6.5, 9, 4, 22, '["amazon","ebay"]', '["credit_card","paypal","postepay"]', 'it', 6, '2026-03-01'),
('ES', 'Spain', 'Ispanya', 32300, 47000000, 93, 68, 40, 6.5, 9, 4, 21, '["amazon","ebay","pccomponentes"]', '["credit_card","paypal"]', 'es', 6, '2026-03-01'),
('NL', 'Netherlands', 'Hollanda', 57800, 17500000, 96, 90, 30, 6.0, 7, 4, 21, '["amazon","bol.com"]', '["ideal","credit_card","paypal"]', 'nl', 8, '2026-03-01'),
('SE', 'Sweden', 'Isvec', 55800, 10500000, 97, 84, 18, 7.0, 9, 3, 25, '["amazon","tradera"]', '["klarna","credit_card","swish"]', 'sv', 9, '2026-03-01'),
('PL', 'Poland', 'Polonya', 18300, 38000000, 87, 65, 20, 5.5, 8, 4, 23, '["allegro","amazon"]', '["blik","credit_card","paypal"]', 'pl', 5, '2026-03-01'),
('TR', 'Turkey', 'Turkiye', 10700, 85000000, 83, 55, 15, 2.0, 3, 0, 20, '["trendyol","hepsiburada","amazon"]', '["credit_card","bank_transfer"]', 'tr', 4, '2026-03-01'),
('JP', 'Japan', 'Japonya', 34000, 125000000, 93, 82, 180, 12.0, 15, 5, 10, '["amazon","rakuten","yahoo"]', '["credit_card","konbini","paypay"]', 'ja', 7, '2026-03-01'),
('CA', 'Canada', 'Kanada', 52100, 40000000, 95, 80, 55, 9.0, 13, 3, 5, '["amazon","ebay","shopify"]', '["credit_card","paypal","interac"]', 'en', 7, '2026-03-01'),
('AU', 'Australia', 'Avustralya', 51800, 26000000, 96, 78, 40, 14.0, 18, 5, 10, '["amazon","ebay","kogan"]', '["credit_card","paypal","afterpay"]', 'en', 7, '2026-03-01'),
('AE', 'United Arab Emirates', 'BAE', 44300, 10000000, 99, 70, 8, 5.0, 7, 5, 5, '["amazon","noon"]', '["credit_card","cod","apple_pay"]', 'ar', 4, '2026-03-01'),
('SA', 'Saudi Arabia', 'Suudi Arabistan', 27600, 36000000, 98, 60, 10, 5.5, 8, 5, 15, '["amazon","noon","jarir"]', '["credit_card","mada","cod"]', 'ar', 3, '2026-03-01'),
('BR', 'Brazil', 'Brezilya', 9000, 215000000, 81, 55, 35, 15.0, 20, 20, 17, '["mercadolibre","amazon","magalu"]', '["pix","credit_card","boleto"]', 'pt', 5, '2026-03-01'),
('MX', 'Mexico', 'Meksika', 11500, 130000000, 76, 45, 20, 12.0, 18, 10, 16, '["mercadolibre","amazon"]', '["credit_card","oxxo","spei"]', 'es', 4, '2026-03-01'),
('IN', 'India', 'Hindistan', 2600, 1430000000, 52, 35, 80, 10.0, 15, 10, 18, '["amazon","flipkart","meesho"]', '["upi","credit_card","cod"]', 'hi', 4, '2026-03-01'),
('KR', 'South Korea', 'Guney Kore', 33200, 52000000, 97, 88, 65, 11.0, 12, 8, 10, '["coupang","gmarket","11st"]', '["credit_card","kakao_pay","naver_pay"]', 'ko', 6, '2026-03-01'),
('SG', 'Singapore', 'Singapur', 65200, 6000000, 96, 75, 6, 8.0, 10, 0, 9, '["shopee","lazada","amazon"]', '["credit_card","paynow","grabpay"]', 'en', 7, '2026-03-01');
