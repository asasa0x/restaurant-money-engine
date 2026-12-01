-- ============================================================================
-- Migration 006: Harden profiles RLS against tenant hijacking & role escalation
-- Target: Supabase PostgreSQL (Postgres 14+)
-- Prevents authenticated users with direct PostgREST access from mutating
-- their own restaurant_id or escalating their role. Profile provisioning
-- happens exclusively via the backend service-role signup flow.
-- ============================================================================

CREATE OR REPLACE FUNCTION public.current_user_role()
RETURNS VARCHAR AS $$
    SELECT role FROM public.profiles WHERE id = auth.uid() LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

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
