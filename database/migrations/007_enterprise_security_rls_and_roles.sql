-- ============================================================================
-- Migration 007: Enterprise SaaS Security Hardening (Roles, Least-Privilege, RLS)
-- Target: Supabase PostgreSQL (Postgres 14+)
-- Reversible: Roll back using 007_enterprise_security_rls_and_roles.down.sql
--
-- What this migration hardens (non-destructive; zero data modified or deleted):
--   1. Extends profiles.role CHECK constraint to include 'platform_admin' and
--      'cashier' while preserving existing 'owner', 'admin', 'manager', 'member'.
--   2. Pins search_path = public, pg_temp on SECURITY DEFINER and trigger
--      functions, and revokes EXECUTE from PUBLIC and anon.
--   3. Revokes direct PostgREST access for the `anon` role across all 8 tenant
--      tables (public QR ordering/LED traffic flows exclusively through Flask).
--   4. Revokes direct INSERT/DELETE on `profiles` and `restaurants` from
--      `authenticated` (tenant & profile lifecycle is backend service-role only).
--   5. Aligns RLS policies on daily_financials, menu_items, recipes,
--      item_sales_logs, profiles, restaurants, orders, and order_items with
--      deny-by-default SaaS RBAC (management vs operations roles).
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. Expand profiles.role CHECK constraint safely
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'public.profiles'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) ILIKE '%role%'
    LOOP
        EXECUTE format('ALTER TABLE public.profiles DROP CONSTRAINT IF EXISTS %I', r.conname);
    END LOOP;
END $$;

ALTER TABLE public.profiles
    ADD CONSTRAINT chk_profiles_role
    CHECK (role IN ('platform_admin', 'owner', 'admin', 'manager', 'cashier', 'member'));

-- ----------------------------------------------------------------------------
-- 2. Harden SECURITY DEFINER helper functions & trigger functions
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
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON FUNCTION public.current_restaurant_id() FROM anon;
        REVOKE ALL ON FUNCTION public.current_user_role() FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        GRANT EXECUTE ON FUNCTION public.current_restaurant_id() TO authenticated;
        GRANT EXECUTE ON FUNCTION public.current_user_role() TO authenticated;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN
        GRANT EXECUTE ON FUNCTION public.current_restaurant_id() TO service_role;
        GRANT EXECUTE ON FUNCTION public.current_user_role() TO service_role;
    END IF;
END $$;

-- Pin search_path on existing trigger functions if present
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname = 'sync_menu_item_prices') THEN
        ALTER FUNCTION public.sync_menu_item_prices() SET search_path = public, pg_temp;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname = 'update_recipe_timestamp') THEN
        ALTER FUNCTION public.update_recipe_timestamp() SET search_path = public, pg_temp;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_proc WHERE pronamespace = 'public'::regnamespace AND proname = 'update_order_timestamp') THEN
        ALTER FUNCTION public.update_order_timestamp() SET search_path = public, pg_temp;
    END IF;
END $$;

-- ----------------------------------------------------------------------------
-- 3. Least-Privilege Database Permissions (Block Direct Anon PostgREST Access)
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 4. Role-Aware, Tenant-Isolated RLS Policies (Defense-in-Depth)
-- ----------------------------------------------------------------------------

-- Ensure RLS is active on every public table
ALTER TABLE public.restaurants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.menu_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.daily_financials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item_sales_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recipes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.order_items ENABLE ROW LEVEL SECURITY;

-- Restaurants: all tenant staff can read; management can update own restaurant only
DROP POLICY IF EXISTS tenant_select_restaurants ON public.restaurants;
CREATE POLICY tenant_select_restaurants ON public.restaurants
    FOR SELECT
    USING (id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_restaurants ON public.restaurants;
CREATE POLICY tenant_update_restaurants ON public.restaurants
    FOR UPDATE
    USING (
        id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    )
    WITH CHECK (id = public.current_restaurant_id());

-- Profiles: users read own profile; management can read staff profiles in same tenant;
-- users can NEVER mutate restaurant_id or role directly.
DROP POLICY IF EXISTS tenant_select_profiles ON public.profiles;
CREATE POLICY tenant_select_profiles ON public.profiles
    FOR SELECT
    USING (
        id = auth.uid()
        OR (
            restaurant_id = public.current_restaurant_id()
            AND public.current_user_role() IN ('owner', 'admin', 'manager')
        )
    );

DROP POLICY IF EXISTS tenant_insert_profiles ON public.profiles;
DROP POLICY IF EXISTS tenant_update_profiles ON public.profiles;
CREATE POLICY tenant_update_profiles ON public.profiles
    FOR UPDATE
    USING (id = auth.uid())
    WITH CHECK (
        id = auth.uid()
        AND restaurant_id IS NOT DISTINCT FROM public.current_restaurant_id()
        AND role IS NOT DISTINCT FROM public.current_user_role()
    );

-- Menu Items: all tenant staff can read; only management can create/edit/delete
DROP POLICY IF EXISTS tenant_select_menu_items ON public.menu_items;
CREATE POLICY tenant_select_menu_items ON public.menu_items
    FOR SELECT
    USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_insert_menu_items ON public.menu_items;
CREATE POLICY tenant_insert_menu_items ON public.menu_items
    FOR INSERT
    WITH CHECK (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_update_menu_items ON public.menu_items;
CREATE POLICY tenant_update_menu_items ON public.menu_items
    FOR UPDATE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    )
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_menu_items ON public.menu_items;
CREATE POLICY tenant_delete_menu_items ON public.menu_items
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

-- Daily Financials: strictly management-only within same tenant
DROP POLICY IF EXISTS tenant_select_daily_financials ON public.daily_financials;
CREATE POLICY tenant_select_daily_financials ON public.daily_financials
    FOR SELECT
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_insert_daily_financials ON public.daily_financials;
CREATE POLICY tenant_insert_daily_financials ON public.daily_financials
    FOR INSERT
    WITH CHECK (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_update_daily_financials ON public.daily_financials;
CREATE POLICY tenant_update_daily_financials ON public.daily_financials
    FOR UPDATE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    )
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_daily_financials ON public.daily_financials;
CREATE POLICY tenant_delete_daily_financials ON public.daily_financials
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

-- Item Sales Logs: strictly management-only within same tenant
DROP POLICY IF EXISTS tenant_select_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_select_item_sales_logs ON public.item_sales_logs
    FOR SELECT
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_insert_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_insert_item_sales_logs ON public.item_sales_logs
    FOR INSERT
    WITH CHECK (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_update_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_update_item_sales_logs ON public.item_sales_logs
    FOR UPDATE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    )
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_item_sales_logs ON public.item_sales_logs;
CREATE POLICY tenant_delete_item_sales_logs ON public.item_sales_logs
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

-- Recipes: strictly management-only for owned menu_items
DROP POLICY IF EXISTS tenant_select_recipes ON public.recipes;
CREATE POLICY tenant_select_recipes ON public.recipes
    FOR SELECT
    USING (
        public.current_user_role() IN ('owner', 'admin', 'manager')
        AND EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_insert_recipes ON public.recipes;
CREATE POLICY tenant_insert_recipes ON public.recipes
    FOR INSERT
    WITH CHECK (
        public.current_user_role() IN ('owner', 'admin', 'manager')
        AND EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_update_recipes ON public.recipes;
CREATE POLICY tenant_update_recipes ON public.recipes
    FOR UPDATE
    USING (
        public.current_user_role() IN ('owner', 'admin', 'manager')
        AND EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    )
    WITH CHECK (
        public.current_user_role() IN ('owner', 'admin', 'manager')
        AND EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

DROP POLICY IF EXISTS tenant_delete_recipes ON public.recipes;
CREATE POLICY tenant_delete_recipes ON public.recipes
    FOR DELETE
    USING (
        public.current_user_role() IN ('owner', 'admin', 'manager')
        AND EXISTS (
            SELECT 1 FROM public.menu_items m
            WHERE m.id = recipes.menu_item_id
              AND m.restaurant_id = public.current_restaurant_id()
        )
    );

-- Orders & Order Items: operations roles (owner/admin/manager/cashier/member) can
-- read & advance order status; only management can delete orders/order_items.
DROP POLICY IF EXISTS tenant_select_orders ON public.orders;
CREATE POLICY tenant_select_orders ON public.orders
    FOR SELECT
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager', 'cashier', 'member')
    );

DROP POLICY IF EXISTS tenant_update_orders ON public.orders;
CREATE POLICY tenant_update_orders ON public.orders
    FOR UPDATE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager', 'cashier', 'member')
    )
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_orders ON public.orders;
CREATE POLICY tenant_delete_orders ON public.orders
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

DROP POLICY IF EXISTS tenant_select_order_items ON public.order_items;
CREATE POLICY tenant_select_order_items ON public.order_items
    FOR SELECT
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager', 'cashier', 'member')
    );

DROP POLICY IF EXISTS tenant_delete_order_items ON public.order_items;
CREATE POLICY tenant_delete_order_items ON public.order_items
    FOR DELETE
    USING (
        restaurant_id = public.current_restaurant_id()
        AND public.current_user_role() IN ('owner', 'admin', 'manager')
    );

-- ----------------------------------------------------------------------------
-- 5. Storage Buckets Security Baseline Note
-- ----------------------------------------------------------------------------
-- Restaurant Money Engine currently uses NO Supabase Storage buckets (menu scans
-- are processed in memory and discarded). If a Storage bucket is added later,
-- keep it private (public = false) and scope storage.objects policies by
-- (storage.foldername(name))[1] = public.current_restaurant_id()::text.

COMMIT;
