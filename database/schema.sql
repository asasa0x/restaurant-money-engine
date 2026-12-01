-- ============================================================================
-- Restaurant Money Engine: Complete Supabase PostgreSQL Schema
-- Idempotent full deployment script for Postgres 14+ / Supabase
-- Includes:
--   - Extensions (uuid-ossp, pgcrypto)
--   - Tables: restaurants, profiles, menu_items, daily_financials, item_sales_logs, recipes
--   - Foreign Keys with CASCADE, Check Constraints, Defaults, Unique Constraints
--   - Performance Indexes
--   - Price synchronization triggers
--   - Row Level Security (RLS) policies for complete multi-tenant data isolation
-- ============================================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ----------------------------------------------------------------------------
-- 1. Table: restaurants (Root Tenant Entity)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.restaurants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    payment_details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_restaurants_name ON public.restaurants(name);

-- ----------------------------------------------------------------------------
-- 2. Table: profiles (User Profile & Tenant Mapping)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    restaurant_id UUID REFERENCES public.restaurants(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member' CONSTRAINT chk_profiles_role CHECK (role IN ('platform_admin', 'owner', 'admin', 'manager', 'cashier', 'member')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_profiles_restaurant_id ON public.profiles(restaurant_id);

-- ----------------------------------------------------------------------------
-- 3. Table: menu_items (Tenant Menu Catalog & Pricing)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.menu_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES public.restaurants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL DEFAULT 'General',
    selling_price NUMERIC(10, 2) NOT NULL CHECK (selling_price >= 0),
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    cost_price NUMERIC(10, 2) NOT NULL DEFAULT 0.0 CHECK (cost_price >= 0),
    cost NUMERIC(10, 2) NOT NULL DEFAULT 0.0 CHECK (cost >= 0),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant_id ON public.menu_items(restaurant_id);
CREATE INDEX IF NOT EXISTS idx_menu_items_restaurant_active ON public.menu_items(restaurant_id, is_active);
CREATE INDEX IF NOT EXISTS idx_menu_items_category ON public.menu_items(restaurant_id, category);

-- Trigger Function: Keep selling_price/price and cost_price/cost in sync
CREATE OR REPLACE FUNCTION public.sync_menu_item_prices()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.selling_price IS NOT NULL AND (NEW.price IS NULL OR NEW.price <> NEW.selling_price) THEN
        NEW.price := NEW.selling_price;
    ELSIF NEW.price IS NOT NULL AND (NEW.selling_price IS NULL OR NEW.selling_price <> NEW.price) THEN
        NEW.selling_price := NEW.price;
    END IF;

    IF NEW.cost_price IS NOT NULL AND (NEW.cost IS NULL OR NEW.cost <> NEW.cost_price) THEN
        NEW.cost := NEW.cost_price;
    ELSIF NEW.cost IS NOT NULL AND (NEW.cost_price IS NULL OR NEW.cost_price <> NEW.cost) THEN
        NEW.cost_price := NEW.cost;
    END IF;

    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_sync_menu_item_prices ON public.menu_items;
CREATE TRIGGER trg_sync_menu_item_prices
BEFORE INSERT OR UPDATE ON public.menu_items
FOR EACH ROW EXECUTE FUNCTION public.sync_menu_item_prices();

-- ----------------------------------------------------------------------------
-- 4. Table: daily_financials (Daily KPIs & Financial Summaries)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.daily_financials (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES public.restaurants(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    gross_sales NUMERIC(12, 2) NOT NULL CHECK (gross_sales >= 0),
    cogs NUMERIC(12, 2) NOT NULL CHECK (cogs >= 0),
    labor_cost NUMERIC(12, 2) NOT NULL CHECK (labor_cost >= 0),
    prime_cost NUMERIC(12, 2) NOT NULL CHECK (prime_cost >= 0),
    prime_cost_pct NUMERIC(6, 2) CHECK (prime_cost_pct IS NULL OR prime_cost_pct >= 0),
    status VARCHAR(20) NOT NULL CHECK (status IN ('HEALTHY', 'ALERT', 'NO_DATA')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_daily_financials_restaurant_date UNIQUE(restaurant_id, date)
);

CREATE INDEX IF NOT EXISTS idx_daily_financials_restaurant_date ON public.daily_financials(restaurant_id, date DESC);

-- ----------------------------------------------------------------------------
-- 5. Table: item_sales_logs (Historical Item Sales for Matrix Calculations)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.item_sales_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES public.restaurants(id) ON DELETE CASCADE,
    item_id UUID NOT NULL REFERENCES public.menu_items(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    sale_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_item_sales_logs_restaurant_item ON public.item_sales_logs(restaurant_id, item_id);
CREATE INDEX IF NOT EXISTS idx_item_sales_logs_restaurant_date ON public.item_sales_logs(restaurant_id, sale_date DESC);

-- ----------------------------------------------------------------------------
-- 6. Table: recipes (Bill of Materials linked to menu_items)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.recipes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    menu_item_id UUID NOT NULL REFERENCES public.menu_items(id) ON DELETE CASCADE,
    ingredient_name VARCHAR(255) NOT NULL,
    quantity NUMERIC(10, 3) NOT NULL CHECK (quantity > 0),
    unit VARCHAR(50) NOT NULL,
    unit_cost NUMERIC(10, 2) NOT NULL CHECK (unit_cost >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_recipes_menu_item_id ON public.recipes(menu_item_id);

CREATE OR REPLACE FUNCTION public.update_recipe_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_update_recipe_timestamp ON public.recipes;
CREATE TRIGGER trg_update_recipe_timestamp
BEFORE UPDATE ON public.recipes
FOR EACH ROW EXECUTE FUNCTION public.update_recipe_timestamp();

-- ----------------------------------------------------------------------------
-- 7. Row Level Security (RLS) & Helper Functions (Hardened search_path)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.current_restaurant_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT restaurant_id FROM public.profiles WHERE id = auth.uid() LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.current_user_role()
RETURNS VARCHAR
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
    SELECT role FROM public.profiles WHERE id = auth.uid() LIMIT 1;
$$;

REVOKE ALL ON FUNCTION public.current_restaurant_id() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.current_user_role() FROM PUBLIC;

ALTER TABLE public.restaurants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.menu_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.daily_financials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_sales_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recipes ENABLE ROW LEVEL SECURITY;

-- Restaurants Policies
DROP POLICY IF EXISTS tenant_select_restaurants ON public.restaurants;
CREATE POLICY tenant_select_restaurants ON public.restaurants
    FOR SELECT USING (id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_restaurants ON public.restaurants;
CREATE POLICY tenant_update_restaurants ON public.restaurants
    FOR UPDATE USING (
        id = public.current_restaurant_id()
        AND EXISTS (
            SELECT 1 FROM public.profiles
            WHERE profiles.id = auth.uid()
              AND profiles.restaurant_id = restaurants.id
              AND profiles.role IN ('owner', 'admin')
        )
    );

-- Profiles Policies (hardened: users cannot self-assign another restaurant_id or escalate role)
DROP POLICY IF EXISTS tenant_select_profiles ON public.profiles;
CREATE POLICY tenant_select_profiles ON public.profiles
    FOR SELECT USING (id = auth.uid() OR restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_insert_profiles ON public.profiles;
DROP POLICY IF EXISTS tenant_update_profiles ON public.profiles;
CREATE POLICY tenant_update_profiles ON public.profiles
    FOR UPDATE USING (id = auth.uid())
    WITH CHECK (
        id = auth.uid()
        AND restaurant_id IS NOT DISTINCT FROM public.current_restaurant_id()
        AND role IS NOT DISTINCT FROM public.current_user_role()
    );

-- Menu Items Policies
DROP POLICY IF EXISTS tenant_select_menu_items ON public.menu_items;
CREATE POLICY tenant_select_menu_items ON public.menu_items
    FOR SELECT USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_insert_menu_items ON public.menu_items;
CREATE POLICY tenant_insert_menu_items ON public.menu_items
    FOR INSERT WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_menu_items ON public.menu_items;
CREATE POLICY tenant_update_menu_items ON public.menu_items
    FOR UPDATE USING (restaurant_id = public.current_restaurant_id())
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_menu_items ON public.menu_items;
CREATE POLICY tenant_delete_menu_items ON public.menu_items
    FOR DELETE USING (restaurant_id = public.current_restaurant_id());

-- Daily Financials Policies
DROP POLICY IF EXISTS tenant_select_daily_financials ON public.daily_financials;
CREATE POLICY tenant_select_daily_financials ON public.daily_financials
    FOR SELECT USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_insert_daily_financials ON public.daily_financials;
CREATE POLICY tenant_insert_daily_financials ON public.daily_financials
    FOR INSERT WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_daily_financials ON public.daily_financials;
CREATE POLICY tenant_update_daily_financials ON public.daily_financials
    FOR UPDATE USING (restaurant_id = public.current_restaurant_id())
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_daily_financials ON public.daily_financials;
CREATE POLICY tenant_delete_daily_financials ON public.daily_financials
    FOR DELETE USING (restaurant_id = public.current_restaurant_id());

-- Item Sales Logs Policies
DROP POLICY IF EXISTS tenant_select_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_select_item_sales_logs ON public.item_sales_logs
    FOR SELECT USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_insert_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_insert_item_sales_logs ON public.item_sales_logs
    FOR INSERT WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_update_item_sales_logs ON public.item_sales_logs
    FOR UPDATE USING (restaurant_id = public.current_restaurant_id())
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_delete_item_sales_logs ON public.item_sales_logs
    FOR DELETE USING (restaurant_id = public.current_restaurant_id());

-- Recipes Policies
DROP POLICY IF EXISTS tenant_select_recipes ON public.recipes;
CREATE POLICY tenant_select_recipes ON public.recipes
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_insert_recipes ON public.recipes;
CREATE POLICY tenant_insert_recipes ON public.recipes
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_update_recipes ON public.recipes;
CREATE POLICY tenant_update_recipes ON public.recipes
    FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    ) WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_delete_recipes ON public.recipes;
CREATE POLICY tenant_delete_recipes ON public.recipes
    FOR DELETE USING (
        EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );



-- ============================================================================
-- Migration 004: Customer QR Orders (orders + order_items)
-- Target: Supabase PostgreSQL (Postgres 14+)
-- Customers place orders through the public QR menu page. Orders are written by
-- the backend (service role) after server-side price verification; restaurant
-- staff read/update them through RLS-protected, tenant-scoped access.
-- Run AFTER 001, 002 and 003.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    restaurant_id UUID NOT NULL REFERENCES public.restaurants(id) ON DELETE CASCADE,
    table_number VARCHAR(30),
    customer_name VARCHAR(100) NOT NULL,
    customer_phone VARCHAR(30),
    notes VARCHAR(500),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'accepted', 'preparing', 'ready', 'completed', 'cancelled')),
    subtotal NUMERIC(12, 2) NOT NULL CHECK (subtotal >= 0),
    total NUMERIC(12, 2) NOT NULL CHECK (total >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.order_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES public.orders(id) ON DELETE CASCADE,
    restaurant_id UUID NOT NULL REFERENCES public.restaurants(id) ON DELETE CASCADE,
    menu_item_id UUID REFERENCES public.menu_items(id) ON DELETE SET NULL,
    item_name VARCHAR(255) NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 99),
    line_total NUMERIC(12, 2) NOT NULL CHECK (line_total >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orders_restaurant_created ON public.orders(restaurant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_orders_restaurant_status ON public.orders(restaurant_id, status);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON public.order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_restaurant_id ON public.order_items(restaurant_id);

-- Keep orders.updated_at current
CREATE OR REPLACE FUNCTION public.update_order_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_update_order_timestamp ON public.orders;
CREATE TRIGGER trg_update_order_timestamp
BEFORE UPDATE ON public.orders
FOR EACH ROW EXECUTE FUNCTION public.update_order_timestamp();

-- ----------------------------------------------------------------------------
-- Row Level Security: tenant staff only. There is intentionally NO anonymous
-- INSERT policy: public ordering goes through the backend API (service role).
-- ----------------------------------------------------------------------------
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.order_items ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_select_orders ON public.orders;
CREATE POLICY tenant_select_orders ON public.orders
    FOR SELECT
    USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_orders ON public.orders;
CREATE POLICY tenant_update_orders ON public.orders
    FOR UPDATE
    USING (restaurant_id = public.current_restaurant_id())
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_orders ON public.orders;
CREATE POLICY tenant_delete_orders ON public.orders
    FOR DELETE
    USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_select_order_items ON public.order_items;
CREATE POLICY tenant_select_order_items ON public.order_items
    FOR SELECT
    USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_order_items ON public.order_items;
CREATE POLICY tenant_delete_order_items ON public.order_items
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

-- Least-privilege table permissions: block direct anonymous PostgREST access
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON TABLE
            public.restaurants,
            public.profiles,
            public.menu_items,
            public.daily_financials,
            public.item_sales_logs,
            public.recipes,
            public.orders,
            public.order_items
        FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE INSERT, DELETE ON TABLE public.profiles FROM authenticated;
        REVOKE INSERT, DELETE ON TABLE public.restaurants FROM authenticated;
    END IF;
END $$;

