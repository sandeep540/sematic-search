

-- Retail PLM domain
CREATE TABLE IF NOT EXISTS seasons (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    season_year INTEGER CHECK (season_year BETWEEN 2000 AND 2100),
    season_type TEXT,
    description TEXT,
    owner_name TEXT,
    starts_on DATE,
    ends_on DATE,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'closed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (ends_on IS NULL OR starts_on IS NULL OR ends_on >= starts_on)
);

CREATE TABLE IF NOT EXISTS vendors (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    contact_name TEXT,
    email TEXT,
    phone TEXT,
    address TEXT,
    country TEXT,
    payment_terms TEXT,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS products (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    season_id BIGINT NOT NULL REFERENCES seasons(id),
    style_number TEXT NOT NULL,
    name TEXT NOT NULL,
    brand TEXT,
    description TEXT,
    category TEXT,
    gender TEXT,
    target_cost NUMERIC(12, 2) CHECK (target_cost IS NULL OR target_cost >= 0),
    launch_date DATE,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'development', 'approved', 'discontinued')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (season_id, style_number)
);

CREATE TABLE IF NOT EXISTS color_skus (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    sku TEXT NOT NULL UNIQUE,
    color_code TEXT NOT NULL,
    color_name TEXT NOT NULL,
    size_code TEXT,
    barcode TEXT UNIQUE,
    material TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'discontinued')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (product_id, color_code)
);

CREATE TABLE IF NOT EXISTS quote_sheets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quote_number TEXT NOT NULL UNIQUE,
    color_sku_id BIGINT NOT NULL REFERENCES color_skus(id) ON DELETE CASCADE,
    vendor_id BIGINT NOT NULL REFERENCES vendors(id),
    quoted_cost NUMERIC(12, 2) NOT NULL CHECK (quoted_cost >= 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    incoterm TEXT,
    payment_terms TEXT,
    freight_cost NUMERIC(12, 2) CHECK (freight_cost IS NULL OR freight_cost >= 0),
    minimum_order_quantity INTEGER CHECK (minimum_order_quantity IS NULL OR minimum_order_quantity > 0),
    lead_time_days INTEGER CHECK (lead_time_days IS NULL OR lead_time_days >= 0),
    valid_from DATE,
    valid_until DATE,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'submitted', 'approved', 'rejected', 'expired')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from)
);

CREATE INDEX IF NOT EXISTS products_season_id_idx ON products (season_id);
CREATE INDEX IF NOT EXISTS color_skus_product_id_idx ON color_skus (product_id);
CREATE INDEX IF NOT EXISTS quote_sheets_color_sku_id_idx ON quote_sheets (color_sku_id);
CREATE INDEX IF NOT EXISTS quote_sheets_vendor_id_idx ON quote_sheets (vendor_id);
