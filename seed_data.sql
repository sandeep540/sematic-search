-- Synthetic data: 80 rows per table.
-- Stable natural keys and ON CONFLICT make this safe to rerun.

INSERT INTO seasons (code, name, season_year, season_type, description, owner_name, starts_on, ends_on, status)
SELECT
    format('SEASON-%s', lpad(i::text, 3, '0')),
    format('%s %s', CASE WHEN i % 2 = 0 THEN 'Spring/Summer' ELSE 'Fall/Winter' END, 2026 + (i / 3)),
    2026 + (i / 3),
    CASE WHEN i % 2 = 0 THEN 'spring_summer' ELSE 'fall_winter' END,
    format('Synthetic assortment for planning cycle %s.', i),
    format('PLM Owner %s', lpad(((i - 1) % 8 + 1)::text, 2, '0')),
    make_date(2026 + (i / 3), CASE WHEN i % 2 = 0 THEN 1 ELSE 7 END, 1),
    make_date(2026 + (i / 3), CASE WHEN i % 2 = 0 THEN 6 ELSE 12 END, 28),
    CASE WHEN i <= 4 THEN 'active' ELSE 'draft' END
FROM generate_series(1, 80) AS series(i)
ON CONFLICT (code) DO NOTHING;

INSERT INTO vendors (code, name, contact_name, email, phone, address, country, payment_terms, status)
SELECT
    format('VENDOR-%s', lpad(i::text, 3, '0')),
    format('Synthetic Supplier %s', lpad(i::text, 3, '0')),
    format('Contact %s', lpad(i::text, 3, '0')),
    format('contact%s@example.test', lpad(i::text, 3, '0')),
    format('+91-90000-%s', lpad(i::text, 5, '0')),
    format('%s Industrial Estate, Manufacturing City', i),
    CASE WHEN i % 3 = 0 THEN 'BD' WHEN i % 3 = 1 THEN 'IN' ELSE 'VN' END,
    CASE WHEN i % 2 = 0 THEN 'Net 30' ELSE 'Net 60' END,
    CASE WHEN i <= 76 THEN 'active' ELSE 'inactive' END
FROM generate_series(1, 80) AS series(i)
ON CONFLICT (code) DO NOTHING;

INSERT INTO products (season_id, style_number, name, brand, description, category, gender, target_cost, launch_date, status)
SELECT
    s.id,
    format('STYLE-%s', lpad(i::text, 3, '0')),
    format('%s Essential Style', CASE WHEN i % 4 = 0 THEN 'Cotton' WHEN i % 4 = 1 THEN 'Relaxed' WHEN i % 4 = 2 THEN 'Tailored' ELSE 'Performance' END),
    CASE WHEN i % 3 = 0 THEN 'Northstar' WHEN i % 3 = 1 THEN 'Everyday Co.' ELSE 'Studio Line' END,
    format('Synthetic product description for style %s.', i),
    CASE WHEN i % 4 = 0 THEN 'Tops' WHEN i % 4 = 1 THEN 'Bottoms' WHEN i % 4 = 2 THEN 'Outerwear' ELSE 'Accessories' END,
    CASE WHEN i % 3 = 0 THEN 'Women' WHEN i % 3 = 1 THEN 'Men' ELSE 'Unisex' END,
    (12.50 + (i % 20) * 1.75)::NUMERIC(12, 2),
    make_date(2026 + (i / 12), ((i - 1) % 12) + 1, 15),
    CASE WHEN i <= 10 THEN 'approved' WHEN i <= 40 THEN 'development' ELSE 'draft' END
FROM generate_series(1, 80) AS series(i)
JOIN seasons AS s ON s.code = format('SEASON-%s', lpad(i::text, 3, '0'))
ON CONFLICT (season_id, style_number) DO NOTHING;

INSERT INTO color_skus (product_id, sku, color_code, color_name, size_code, barcode, material, status)
SELECT
    p.id,
    format('SKU-%s-BLK-M', lpad(i::text, 3, '0')),
    'BLK',
    'Black',
    CASE WHEN i % 4 = 0 THEN 'L' WHEN i % 4 = 1 THEN 'S' WHEN i % 4 = 2 THEN 'M' ELSE 'XL' END,
    format('8900000%s', lpad(i::text, 6, '0')),
    CASE WHEN i % 3 = 0 THEN '100% Cotton' WHEN i % 3 = 1 THEN 'Cotton Blend' ELSE 'Recycled Polyester' END,
    CASE WHEN i <= 72 THEN 'active' ELSE 'draft' END
FROM generate_series(1, 80) AS series(i)
JOIN products AS p ON p.style_number = format('STYLE-%s', lpad(i::text, 3, '0'))
ON CONFLICT (sku) DO NOTHING;

INSERT INTO quote_sheets (quote_number, color_sku_id, vendor_id, quoted_cost, currency, incoterm, payment_terms, freight_cost, minimum_order_quantity, lead_time_days, valid_from, valid_until, status, notes)
SELECT
    format('QUOTE-%s', lpad(i::text, 3, '0')),
    c.id,
    v.id,
    (14.25 + (i % 15) * 0.85)::NUMERIC(12, 2),
    CASE WHEN i % 5 = 0 THEN 'EUR' ELSE 'USD' END,
    CASE WHEN i % 3 = 0 THEN 'FOB' WHEN i % 3 = 1 THEN 'EXW' ELSE 'CIF' END,
    CASE WHEN i % 2 = 0 THEN 'Net 30' ELSE 'Net 60' END,
    (0.50 + (i % 8) * 0.25)::NUMERIC(12, 2),
    100 + (i % 6) * 100,
    30 + (i % 8) * 5,
    DATE '2026-01-15' + (i % 30),
    DATE '2026-04-15' + (i % 30),
    CASE WHEN i <= 20 THEN 'approved' WHEN i <= 60 THEN 'submitted' ELSE 'draft' END,
    format('Synthetic quote for vendor %s and style %s.', i, i)
FROM generate_series(1, 80) AS series(i)
JOIN color_skus AS c ON c.sku = format('SKU-%s-BLK-M', lpad(i::text, 3, '0'))
JOIN vendors AS v ON v.code = format('VENDOR-%s', lpad(i::text, 3, '0'))
ON CONFLICT (quote_number) DO NOTHING;
