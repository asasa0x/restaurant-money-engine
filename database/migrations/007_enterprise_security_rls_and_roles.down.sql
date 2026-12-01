-- ============================================================================
-- Rollback for Migration 007: Enterprise SaaS Security Hardening
-- Target: Supabase PostgreSQL (Postgres 14+)
-- Safely reverts Migration 007 RLS policies to Migration 006 baseline without
-- deleting any tenant data. Note: The expanded role CHECK constraint is kept
-- if any rows already use 'platform_admin' or 'cashier' to remain non-destructive.
-- ============================================================================

BEGIN;

-- Restore Migration 006 baseline RLS policies (still preserving tenant isolation
-- and preventing self-escalation on profiles).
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

DROP POLICY IF EXISTS tenant_select_profiles ON public.profiles;
CREATE POLICY tenant_select_profiles ON public.profiles
    FOR SELECT USING (id = auth.uid() OR restaurant_id = public.current_restaurant_id());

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

DROP POLICY IF EXISTS tenant_select_orders ON public.orders;
CREATE POLICY tenant_select_orders ON public.orders
    FOR SELECT USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_update_orders ON public.orders;
CREATE POLICY tenant_update_orders ON public.orders
    FOR UPDATE USING (restaurant_id = public.current_restaurant_id())
    WITH CHECK (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_orders ON public.orders;
CREATE POLICY tenant_delete_orders ON public.orders
    FOR DELETE USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_select_order_items ON public.order_items;
CREATE POLICY tenant_select_order_items ON public.order_items
    FOR SELECT USING (restaurant_id = public.current_restaurant_id());

DROP POLICY IF EXISTS tenant_delete_order_items ON public.order_items;
CREATE POLICY tenant_delete_order_items ON public.order_items
    FOR DELETE USING (restaurant_id = public.current_restaurant_id());

-- Re-grant INSERT/DELETE on profiles/restaurants only if explicitly rolling back
-- (anon stays revoked unless manually restored; uncomment if needed):
-- GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.profiles TO authenticated;

-- Shrink role CHECK constraint only if no rows use the new roles
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM public.profiles WHERE role IN ('platform_admin', 'cashier')
    ) THEN
        ALTER TABLE public.profiles DROP CONSTRAINT IF EXISTS chk_profiles_role;
        ALTER TABLE public.profiles
            ADD CONSTRAINT chk_profiles_role
            CHECK (role IN ('owner', 'admin', 'manager', 'member'));
    END IF;
END $$;

COMMIT;
