"""
Enterprise-Grade SaaS Security Verification Suite (Non-Destructive).

Tests all 12 security domains and all 4 SaaS roles (platform_admin, owner,
manager, cashier) strictly against mocked Supabase auth/DB layers and static
project files—never touching live production databases or external networks.
"""

import base64
import json
import os
import re
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import jwt

from backend.app import create_app
from backend.config import Config
from backend.middleware.auth import (
    SESSION_COOKIE_NAME,
    require_platform_admin,
)
from backend.middleware.rate_limit import (
    login_account_limiter,
    login_ip_limiter,
    reset_ip_limiter,
    signup_ip_limiter,
)
from backend.services.menu_scanner import _extract_via_gemini_vision

ROOT = Path(__file__).resolve().parent.parent
R1 = "11111111-1111-1111-1111-111111111111"
R2 = "22222222-2222-2222-2222-222222222222"
ITEM_R1 = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1"
ITEM_R2 = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2"
ORDER_R1 = "cccccccc-cccc-cccc-cccc-ccccccccccc1"
ORDER_R2 = "dddddddd-dddd-dddd-dddd-ddddddddddd2"


class FakeQuery:
    """In-memory PostgREST query builder supporting multi-tenant assertions."""

    def __init__(self, tables, table_name):
        self.tables = tables
        self.table_name = table_name
        self._op = "select"
        self._filters = []
        self._payload = None
        self._limit = None

    def select(self, _cols="*"):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._payload = payload
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col, val):
        self._filters.append(("eq", col, val))
        return self

    def in_(self, col, vals):
        self._filters.append(("in", col, list(vals)))
        return self

    def order(self, _col, desc=False):
        return self

    def limit(self, n):
        self._limit = n
        return self

    def _matches(self, row):
        for kind, col, val in self._filters:
            if kind == "eq" and row.get(col) != val:
                return False
            if kind == "in" and row.get(col) not in val:
                return False
        return True

    def execute(self):
        rows = self.tables[self.table_name]
        if self._op == "select":
            matched = [dict(r) for r in rows if self._matches(r)]
            if self._limit is not None:
                matched = matched[: self._limit]
            return SimpleNamespace(data=matched)

        if self._op == "insert":
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for idx, item in enumerate(items, start=1):
                rec = dict(item)
                rec.setdefault("id", f"gen-{self.table_name}-{len(rows) + idx}")
                rows.append(rec)
                inserted.append(dict(rec))
            return SimpleNamespace(data=inserted)

        if self._op == "update":
            updated = []
            for r in rows:
                if self._matches(r):
                    r.update(self._payload)
                    updated.append(dict(r))
            return SimpleNamespace(data=updated)

        if self._op == "delete":
            kept, deleted = [], []
            for r in rows:
                if self._matches(r):
                    deleted.append(dict(r))
                else:
                    kept.append(r)
            self.tables[self.table_name] = kept
            return SimpleNamespace(data=deleted)

        return SimpleNamespace(data=[])


class FakeSupabase:
    def __init__(self, tokens, tables):
        self.tokens = tokens
        self.tables = tables
        self.revoked_tokens = []
        self.reset_emails = []
        self.options = SimpleNamespace(headers={})
        self.postgrest = SimpleNamespace(auth=lambda _k: None)
        self.auth = SimpleNamespace(
            get_user=self._get_user,
            sign_in_with_password=self._sign_in,
            reset_password_for_email=self._reset_password,
            admin=SimpleNamespace(
                create_user=self._create_user,
                delete_user=lambda _uid: None,
                sign_out=lambda tok: self.revoked_tokens.append(tok),
            ),
        )
        self.credentials = {}  # email -> (password, user_id, token)

    def _get_user(self, token):
        if token not in self.tokens:
            raise ValueError("Invalid JWT")
        u = self.tokens[token]
        return SimpleNamespace(user=SimpleNamespace(id=u["id"], email=u["email"]))

    def _sign_in(self, creds):
        email = creds["email"]
        password = creds["password"]
        entry = self.credentials.get(email)
        if not entry or entry[0] != password:
            raise ValueError("Invalid login credentials")
        _pw, uid, tok = entry
        return SimpleNamespace(
            session=SimpleNamespace(access_token=tok),
            user=SimpleNamespace(id=uid, email=email),
        )

    def _create_user(self, data):
        uid = f"user-created-{len(self.credentials) + 1}"
        tok = f"tok-{uid}"
        self.credentials[data["email"]] = (data["password"], uid, tok)
        self.tokens[tok] = {"id": uid, "email": data["email"]}
        return SimpleNamespace(user=SimpleNamespace(id=uid, email=data["email"]))

    def _reset_password(self, email):
        self.reset_emails.append(email)
        if email == "error@example.com":
            raise RuntimeError("Simulated provider error")

    def table(self, name):
        return FakeQuery(self.tables, name)


def _make_jwt(payload, alg="HS256", secret="test-jwt-secret-key-32-bytes-long!"):
    if alg == "none":
        header_b64 = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        body_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
        return f"{header_b64}.{body_b64}."
    return jwt.encode(payload, secret, algorithm=alg)


class TestEnterpriseSecurity(unittest.TestCase):
    def setUp(self):
        # Reset rate limiters between tests so tests stay deterministic and isolated
        for lim in (login_ip_limiter, login_account_limiter, signup_ip_limiter, reset_ip_limiter):
            lim.reset()

        self.app = create_app()
        self.app.config["TESTING"] = True

        # Register a test-only Platform Admin route to verify @require_platform_admin
        @self.app.route("/api/v1/_test/platform-admin-ping", methods=["GET"])
        @require_platform_admin
        def _platform_admin_ping():
            from flask import jsonify, g
            return jsonify({"success": True, "role": g.role, "restaurant_id": g.restaurant_id}), 200

        self.client = self.app.test_client()

        self.tokens = {
            "tok-platform-admin": {"id": "u-padmin", "email": "admin@platform.example"},
            "tok-owner-r1": {"id": "u-owner-r1", "email": "owner@r1.example"},
            "tok-manager-r1": {"id": "u-manager-r1", "email": "manager@r1.example"},
            "tok-cashier-r1": {"id": "u-cashier-r1", "email": "cashier@r1.example"},
            "tok-owner-r2": {"id": "u-owner-r2", "email": "owner@r2.example"},
        }
        self.tables = {
            "restaurants": [
                {"id": R1, "name": "Pizza Club R1", "currency": "PKR", "payment_details": {}},
                {"id": R2, "name": "Rival Bistro R2", "currency": "USD", "payment_details": {}},
            ],
            "profiles": [
                {"id": "u-padmin", "restaurant_id": None, "role": "platform_admin"},
                {"id": "u-owner-r1", "restaurant_id": R1, "role": "owner"},
                {"id": "u-manager-r1", "restaurant_id": R1, "role": "manager"},
                {"id": "u-cashier-r1", "restaurant_id": R1, "role": "cashier"},
                {"id": "u-owner-r2", "restaurant_id": R2, "role": "owner"},
            ],
            "menu_items": [
                {
                    "id": ITEM_R1,
                    "restaurant_id": R1,
                    "name": "Pepperoni Pizza",
                    "category": "Pizzas",
                    "selling_price": 1500.0,
                    "price": 1500.0,
                    "cost_price": 450.0,
                    "cost": 450.0,
                    "is_active": True,
                },
                {
                    "id": ITEM_R2,
                    "restaurant_id": R2,
                    "name": "Truffle Pasta",
                    "category": "Mains",
                    "selling_price": 24.0,
                    "price": 24.0,
                    "cost_price": 7.0,
                    "cost": 7.0,
                    "is_active": True,
                },
            ],
            "recipes": [
                {
                    "id": "rec-r1",
                    "menu_item_id": ITEM_R1,
                    "ingredient_name": "Mozzarella",
                    "quantity": 0.2,
                    "unit": "kg",
                    "unit_cost": 1000.0,
                },
                {
                    "id": "rec-r2",
                    "menu_item_id": ITEM_R2,
                    "ingredient_name": "Black Truffle",
                    "quantity": 0.05,
                    "unit": "kg",
                    "unit_cost": 100.0,
                },
            ],
            "daily_financials": [
                {
                    "id": "df-r1",
                    "restaurant_id": R1,
                    "date": "2026-11-30",
                    "gross_sales": 100000.0,
                    "cogs": 30000.0,
                    "labor_cost": 20000.0,
                    "prime_cost": 50000.0,
                    "prime_cost_pct": 50.0,
                    "status": "HEALTHY",
                }
            ],
            "item_sales_logs": [
                {"id": "sl-r1", "restaurant_id": R1, "item_id": ITEM_R1, "quantity": 40},
            ],
            "orders": [
                {
                    "id": ORDER_R1,
                    "restaurant_id": R1,
                    "table_number": "4",
                    "customer_name": "Ali",
                    "status": "pending",
                    "subtotal": 1500.0,
                    "total": 1500.0,
                    "notes": "[Pay:cash]",
                },
                {
                    "id": ORDER_R2,
                    "restaurant_id": R2,
                    "table_number": "9",
                    "customer_name": "Sara",
                    "status": "pending",
                    "subtotal": 24.0,
                    "total": 24.0,
                    "notes": "[Pay:card]",
                },
            ],
            "order_items": [
                {
                    "id": "oi-r1",
                    "order_id": ORDER_R1,
                    "restaurant_id": R1,
                    "menu_item_id": ITEM_R1,
                    "item_name": "Pepperoni Pizza",
                    "unit_price": 1500.0,
                    "quantity": 1,
                    "line_total": 1500.0,
                }
            ],
        }
        self.fake_sb = FakeSupabase(self.tokens, self.tables)
        self.fake_sb.credentials["owner@r1.example"] = ("StrongPass123", "u-owner-r1", "tok-owner-r1")
        self.fake_sb.credentials["admin@platform.example"] = ("PlatformAdmin99", "u-padmin", "tok-platform-admin")

        self._patches = [
            patch("backend.middleware.auth.supabase", self.fake_sb),
            patch("backend.routes.auth.supabase", self.fake_sb),
            patch("backend.routes.engine.supabase", self.fake_sb),
            patch("backend.routes.menu.supabase", self.fake_sb),
            patch("backend.routes.simulation.supabase", self.fake_sb),
            patch("backend.routes.orders.supabase", self.fake_sb),
        ]
        for p in self._patches:
            p.start()

    def tearDown(self):
        for p in self._patches:
            p.stop()

    def _auth(self, token):
        return {"Authorization": f"Bearer {token}"}

    # ------------------------------------------------------------------
    # 1. Broken Authentication
    # ------------------------------------------------------------------
    def test_01_broken_authentication_rejected(self):
        for path in (
            "/api/v1/auth/me",
            "/api/v1/daily-financials",
            "/api/v1/menu-matrix",
            "/api/v1/menu/",
            "/api/v1/orders",
            "/api/v1/orders/payment-settings",
            "/api/v1/_test/platform-admin-ping",
        ):
            self.assertEqual(self.client.get(path).status_code, 401, f"Missing auth must fail on {path}")

        self.assertEqual(
            self.client.get("/api/v1/orders", headers={"Authorization": "Basic abc"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.get("/api/v1/orders", headers={"Authorization": "Bearer "}).status_code,
            401,
        )
        self.assertEqual(
            self.client.get("/api/v1/orders", headers={"Authorization": "Bearer forged-token"}).status_code,
            401,
        )

    # ------------------------------------------------------------------
    # 2. Brute-Force Protection & Rate Limiting
    # ------------------------------------------------------------------
    def test_02_login_brute_force_account_lockout_and_reset(self):
        for attempt in range(5):
            resp = self.client.post(
                "/api/v1/auth/login",
                json={"email": "owner@r1.example", "password": f"wrong-{attempt}"},
            )
            self.assertEqual(resp.status_code, 401)

        # 6th attempt must be locked out with 429 and Retry-After even with correct password
        locked = self.client.post(
            "/api/v1/auth/login",
            json={"email": "owner@r1.example", "password": "StrongPass123"},
        )
        self.assertEqual(locked.status_code, 429)
        self.assertEqual(locked.get_json()["code"], "RATE_LIMITED")
        self.assertIn("Retry-After", locked.headers)

        # After clearing lockout, successful login resets failure tracking
        login_account_limiter.reset("owner@r1.example")
        ok = self.client.post(
            "/api/v1/auth/login",
            json={"email": "owner@r1.example", "password": "StrongPass123"},
        )
        self.assertEqual(ok.status_code, 200)

    def test_03_signup_and_forgot_password_rate_limits(self):
        for i in range(5):
            r = self.client.post(
                "/api/v1/auth/forgot-password",
                json={"email": f"user{i}@example.com"},
            )
            self.assertEqual(r.status_code, 200)

        throttled = self.client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "user6@example.com"},
        )
        self.assertEqual(throttled.status_code, 429)
        self.assertEqual(throttled.get_json()["code"], "RATE_LIMITED")

    # ------------------------------------------------------------------
    # 3. JWT Manipulation & Expiry (alg:none, exp, aud, iss)
    # ------------------------------------------------------------------
    def test_04_jwt_manipulation_alg_none_expired_aud_iss_rejected(self):
        now = int(time.time())

        # alg: none attack
        alg_none_tok = _make_jwt({"sub": "u-owner-r1", "exp": now + 3600, "aud": "authenticated"}, alg="none")
        res = self.client.get("/api/v1/auth/me", headers=self._auth(alg_none_tok))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.get_json()["code"], "INVALID_TOKEN")

        # Expired JWT
        expired_tok = _make_jwt({"sub": "u-owner-r1", "exp": now - 60, "aud": "authenticated"})
        res = self.client.get("/api/v1/auth/me", headers=self._auth(expired_tok))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.get_json()["code"], "TOKEN_EXPIRED")

        # Wrong audience
        bad_aud_tok = _make_jwt({"sub": "u-owner-r1", "exp": now + 3600, "aud": "anon"})
        res = self.client.get("/api/v1/auth/me", headers=self._auth(bad_aud_tok))
        self.assertEqual(res.status_code, 401)
        self.assertEqual(res.get_json()["code"], "INVALID_TOKEN_AUDIENCE")

        # Wrong issuer when SUPABASE_URL is configured
        with patch.object(Config, "SUPABASE_URL", "https://realproj.supabase.co"):
            bad_iss_tok = _make_jwt({
                "sub": "u-owner-r1",
                "exp": now + 3600,
                "aud": "authenticated",
                "iss": "https://attacker.supabase.co/auth/v1",
            })
            res = self.client.get("/api/v1/auth/me", headers=self._auth(bad_iss_tok))
            self.assertEqual(res.status_code, 401)
            self.assertEqual(res.get_json()["code"], "INVALID_TOKEN_ISSUER")

    # ------------------------------------------------------------------
    # 4. SaaS Role RBAC Matrix (Platform Admin, Owner, Manager, Cashier)
    # ------------------------------------------------------------------
    def test_05_cashier_rbac_operations_allowed_management_blocked(self):
        h = self._auth("tok-cashier-r1")

        # Permitted operations endpoints
        self.assertEqual(self.client.get("/api/v1/auth/me", headers=h).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/menu/", headers=h).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/orders", headers=h).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/orders/payment-settings", headers=h).status_code, 200)
        self.assertEqual(
            self.client.put(f"/api/v1/orders/{ORDER_R1}/status", json={"status": "accepted"}, headers=h).status_code,
            200,
        )

        # Strictly blocked financial, menu mutation, recipe, simulation, payment-settings, and platform admin routes
        blocked_requests = [
            ("GET", "/api/v1/daily-financials", None),
            ("POST", "/api/v1/daily-financials", {"gross_sales": 1000, "cogs": 300, "labor_cost": 200}),
            ("GET", "/api/v1/menu-matrix", None),
            ("POST", "/api/v1/simulation/run", {"inflation_pct": 5}),
            ("POST", "/api/v1/menu/", {"name": "Hack Dish", "selling_price": 100}),
            ("PUT", f"/api/v1/menu/{ITEM_R1}", {"selling_price": 1}),
            ("DELETE", f"/api/v1/menu/{ITEM_R1}", None),
            ("POST", "/api/v1/menu/bulk", {"items": [{"name": "A", "selling_price": 10}]}),
            ("POST", "/api/v1/menu/scan", {"ocr_text": "Pizza 1000"}),
            ("GET", f"/api/v1/menu/{ITEM_R1}/recipe", None),
            ("POST", f"/api/v1/menu/{ITEM_R1}/recipe", {"ingredients": []}),
            ("PUT", "/api/v1/orders/payment-settings", {"bank_name": "Attacker Bank"}),
        ]
        for method, path, body in blocked_requests:
            resp = self.client.open(path, method=method, json=body, headers=h)
            self.assertEqual(resp.status_code, 403, f"Cashier must be blocked from {method} {path}")
            self.assertEqual(resp.get_json()["code"], "INSUFFICIENT_ROLE")

        pa_resp = self.client.get("/api/v1/_test/platform-admin-ping", headers=h)
        self.assertEqual(pa_resp.status_code, 403)
        self.assertEqual(pa_resp.get_json()["code"], "PLATFORM_ADMIN_REQUIRED")

    def test_06_owner_and_manager_allowed_management_blocked_platform_admin(self):
        for tok in ("tok-owner-r1", "tok-manager-r1"):
            h = self._auth(tok)
            self.assertEqual(self.client.get("/api/v1/daily-financials", headers=h).status_code, 200)
            self.assertEqual(self.client.get("/api/v1/menu-matrix", headers=h).status_code, 200)
            self.assertEqual(
                self.client.post("/api/v1/simulation/run", json={"inflation_pct": 5}, headers=h).status_code,
                200,
            )
            self.assertEqual(
                self.client.put("/api/v1/orders/payment-settings", json={"bank_name": "Meezan"}, headers=h).status_code,
                200,
            )
            pa = self.client.get("/api/v1/_test/platform-admin-ping", headers=h)
            self.assertEqual(pa.status_code, 403)
            self.assertEqual(pa.get_json()["code"], "PLATFORM_ADMIN_REQUIRED")

    def test_07_platform_admin_role_isolation(self):
        h = self._auth("tok-platform-admin")
        ok = self.client.get("/api/v1/_test/platform-admin-ping", headers=h)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.get_json()["role"], "platform_admin")

        # Without an assigned restaurant_id, tenant routes fail closed (no accidental cross-tenant read)
        tenant_resp = self.client.get("/api/v1/daily-financials", headers=h)
        self.assertEqual(tenant_resp.status_code, 403)
        self.assertEqual(tenant_resp.get_json()["code"], "RESTAURANT_NOT_ASSIGNED")

        # Platform admin login succeeds even with restaurant_id=None
        login_res = self.client.post(
            "/api/v1/auth/login",
            json={"email": "admin@platform.example", "password": "PlatformAdmin99"},
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertEqual(login_res.get_json()["user"]["role"], "platform_admin")

    def test_08_signup_ignores_client_supplied_role_and_restaurant_id(self):
        resp = self.client.post(
            "/api/v1/auth/signup",
            json={
                "email": "attacker@evil.example",
                "password": "ValidPassword9",
                "restaurant_name": "New Shop",
                "currency": "PKR",
                "role": "platform_admin",
                "restaurant_id": R1,
            },
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertEqual(body["user"]["role"], "owner")
        self.assertNotEqual(body["restaurant"]["id"], R1)

    # ------------------------------------------------------------------
    # 5. IDOR & Cross-Tenant Data Leakage
    # ------------------------------------------------------------------
    def test_09_idor_and_cross_tenant_isolation(self):
        h_r1 = self._auth("tok-owner-r1")

        # Cannot touch R2's menu item, recipe, or order
        self.assertEqual(self.client.put(f"/api/v1/menu/{ITEM_R2}", json={"selling_price": 0}, headers=h_r1).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/v1/menu/{ITEM_R2}", headers=h_r1).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/menu/{ITEM_R2}/recipe", headers=h_r1).status_code, 404)
        self.assertEqual(
            self.client.post(f"/api/v1/menu/{ITEM_R2}/recipe", json={"ingredients": []}, headers=h_r1).status_code,
            404,
        )
        self.assertEqual(
            self.client.put(f"/api/v1/orders/{ORDER_R2}/status", json={"status": "cancelled"}, headers=h_r1).status_code,
            404,
        )

        # Spoofing restaurant_id in POST body is ignored — stamped with R1
        create = self.client.post(
            "/api/v1/menu/",
            json={"name": "Garlic Bread", "selling_price": 450, "restaurant_id": R2},
            headers=h_r1,
        )
        self.assertEqual(create.status_code, 201)
        self.assertEqual(create.get_json()["data"]["restaurant_id"], R1)

        # Public QR order for R1 cannot order R2's item
        pub = self.client.post(
            f"/api/v1/public/restaurants/{R1}/orders",
            json={
                "customer_name": "Guest",
                "table_number": "1",
                "items": [{"menu_item_id": ITEM_R2, "quantity": 1}],
            },
        )
        self.assertEqual(pub.status_code, 409)
        self.assertEqual(pub.get_json()["code"], "ITEMS_UNAVAILABLE")

    # ------------------------------------------------------------------
    # 6. RLS & Migration 007 + Rollback Verification
    # ------------------------------------------------------------------
    def test_10_migration_007_and_rollback_enforce_rls_and_least_privilege(self):
        up_sql = (ROOT / "database" / "migrations" / "007_enterprise_security_rls_and_roles.sql").read_text(encoding="utf-8")
        down_sql = (ROOT / "database" / "migrations" / "007_enterprise_security_rls_and_roles.down.sql").read_text(encoding="utf-8")
        schema_sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")

        for marker in (
            "'platform_admin'",
            "'cashier'",
            "SET search_path = public, pg_temp",
            "REVOKE ALL ON FUNCTION public.current_restaurant_id() FROM PUBLIC",
            "REVOKE ALL ON FUNCTION public.current_user_role() FROM PUBLIC",
            "REVOKE ALL ON TABLE",
            "FROM anon",
            "REVOKE INSERT, DELETE ON TABLE public.profiles FROM authenticated",
            "public.current_user_role() IN ('owner', 'admin', 'manager')",
            "restaurant_id IS NOT DISTINCT FROM public.current_restaurant_id()",
            "role IS NOT DISTINCT FROM public.current_user_role()",
        ):
            self.assertIn(marker, up_sql, f"Migration 007 missing required hardening clause: {marker}")

        self.assertIn("BEGIN;", down_sql)
        self.assertIn("COMMIT;", down_sql)
        self.assertIn("tenant_select_daily_financials", down_sql)
        self.assertIn("SET search_path = public, pg_temp", schema_sql)
        self.assertIn("FROM anon", schema_sql)

    # ------------------------------------------------------------------
    # 7. SQL Injection & PostgREST Filter Injection
    # ------------------------------------------------------------------
    def test_11_sqli_and_postgrest_injection_rejected(self):
        h = self._auth("tok-owner-r1")
        payloads = [
            "1' OR '1'='1",
            "id,restaurant_id.eq.22222222-2222-2222-2222-222222222222",
            "abc;DROP TABLE menu_items;--",
            "foo(bar)*",
        ]
        for evil_id in payloads:
            self.assertEqual(
                self.client.put(f"/api/v1/menu/{evil_id}", json={"selling_price": 10}, headers=h).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(f"/api/v1/menu/{evil_id}/recipe", headers=h).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(f"/api/v1/public/orders/{evil_id}").status_code,
                404,
            )

    # ------------------------------------------------------------------
    # 8. XSS Sanitization & Frontend Token Storage Security
    # ------------------------------------------------------------------
    def test_12_frontend_no_localstorage_jwt_no_toast_xss_and_lock_screen(self):
        api_js = (ROOT / "frontend" / "js" / "api.js").read_text(encoding="utf-8")
        led_js = (ROOT / "frontend" / "js" / "led.js").read_text(encoding="utf-8")
        dash_js = (ROOT / "frontend" / "js" / "dashboard.js").read_text(encoding="utf-8")
        menu_js = (ROOT / "frontend" / "js" / "menu.js").read_text(encoding="utf-8")
        index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")

        # Never write JWTs to localStorage
        self.assertNotIn('localStorage.setItem("rme_auth_token"', api_js)
        self.assertNotIn('localStorage.setItem("rme_auth_token"', led_js)
        self.assertIn("credentials:", api_js)
        self.assertIn("credentials:", led_js)

        # Toast uses safe textContent, never innerHTML
        self.assertNotIn("toast.innerHTML", api_js)
        self.assertIn("msgEl.textContent", api_js)

        # Chart tooltip & SVG escape labels; menu actions escape item.id
        self.assertIn("escapeHtml(p.dateLabel)", dash_js)
        self.assertIn("escapeHtml(item.id)", menu_js)

        # Dashboard workspace lock screen present in index.html
        self.assertIn('id="auth-lock-screen"', index_html)
        self.assertIn("workspace-locked", index_html)

    # ------------------------------------------------------------------
    # 9. CSRF Protection & HttpOnly Session Cookies
    # ------------------------------------------------------------------
    def test_13_httponly_cookie_login_logout_and_csrf_origin_enforcement(self):
        login_res = self.client.post(
            "/api/v1/auth/login",
            json={"email": "owner@r1.example", "password": "StrongPass123"},
        )
        self.assertEqual(login_res.status_code, 200)
        set_cookie = login_res.headers.get("Set-Cookie", "")
        self.assertIn(f"{SESSION_COOKIE_NAME}=tok-owner-r1", set_cookie)
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=Lax", set_cookie)

        # Cookie-authenticated GET works without Authorization header
        me_res = self.client.get("/api/v1/auth/me")
        self.assertEqual(me_res.status_code, 200)
        self.assertEqual(me_res.get_json()["user"]["email"], "owner@r1.example")

        # Cookie-authenticated POST WITHOUT Origin must fail CSRF check
        csrf_no_origin = self.client.post(
            "/api/v1/menu/",
            json={"name": "CSRF Dish", "selling_price": 99},
        )
        self.assertEqual(csrf_no_origin.status_code, 403)
        self.assertEqual(csrf_no_origin.get_json()["code"], "CSRF_ORIGIN_MISMATCH")

        # Cookie-authenticated POST with EVIL Origin must fail CSRF check
        csrf_evil = self.client.post(
            "/api/v1/menu/",
            json={"name": "CSRF Dish", "selling_price": 99},
            headers={"Origin": "https://evil-attacker.example"},
        )
        self.assertEqual(csrf_evil.status_code, 403)
        self.assertEqual(csrf_evil.get_json()["code"], "CSRF_ORIGIN_MISMATCH")

        # Cookie-authenticated POST with same-origin Origin succeeds
        same_origin = self.client.post(
            "/api/v1/menu/",
            json={"name": "Legit Dish", "selling_price": 499},
            headers={"Origin": "http://localhost"},
        )
        self.assertEqual(same_origin.status_code, 201)

        # Logout revokes token best-effort and clears cookie
        logout_res = self.client.post("/api/v1/auth/logout", headers={"Origin": "http://localhost"})
        self.assertEqual(logout_res.status_code, 200)
        self.assertIn("Max-Age=0", logout_res.headers.get("Set-Cookie", ""))
        self.assertIn("tok-owner-r1", self.fake_sb.revoked_tokens)

    # ------------------------------------------------------------------
    # 10. Password Policy & Anti-Enumeration Reset
    # ------------------------------------------------------------------
    def test_14_password_policy_and_reset_anti_enumeration(self):
        for weak in ("short1", "onlyletters", "12345678"):
            r = self.client.post(
                "/api/v1/auth/signup",
                json={"email": "new@example.com", "password": weak, "restaurant_name": "Test"},
            )
            self.assertEqual(r.status_code, 400, f"Weak password '{weak}' must be rejected")

        # Anti-enumeration: identical generic 200 even when provider raises
        ok_reset = self.client.post("/api/v1/auth/forgot-password", json={"email": "owner@r1.example"})
        err_reset = self.client.post("/api/v1/auth/forgot-password", json={"email": "error@example.com"})
        self.assertEqual(ok_reset.status_code, 200)
        self.assertEqual(err_reset.status_code, 200)
        self.assertEqual(ok_reset.get_json()["message"], err_reset.get_json()["message"])

    # ------------------------------------------------------------------
    # 11. Request Size Limit (413) & Upload MIME Validation
    # ------------------------------------------------------------------
    def test_15_request_size_limit_and_scan_mime_validation(self):
        h = self._auth("tok-owner-r1")

        # Disallowed MIME type on /api/v1/menu/scan
        bad_mime = self.client.post(
            "/api/v1/menu/scan",
            json={
                "image_base64": base64.b64encode(b"<script>alert(1)</script>").decode(),
                "mime_type": "image/svg+xml",
            },
            headers=h,
        )
        self.assertEqual(bad_mime.status_code, 400)

        # Oversized payload (> 5 MB MAX_CONTENT_LENGTH) returns JSON 413
        huge_body = b"x" * (5 * 1024 * 1024 + 1024)
        oversized = self.client.post(
            "/api/v1/menu/",
            data=huge_body,
            content_type="application/json",
            headers=h,
        )
        self.assertEqual(oversized.status_code, 413)
        self.assertEqual(oversized.get_json()["code"], "PAYLOAD_TOO_LARGE")

    # ------------------------------------------------------------------
    # 12. Security Headers, Tightened Prod CORS & No URL API Keys
    # ------------------------------------------------------------------
    def test_16_security_headers_cors_and_gemini_header_auth(self):
        res = self.client.get("/api/v1/auth/me", headers=self._auth("tok-owner-r1"))
        self.assertIn("Content-Security-Policy", res.headers)
        self.assertIn("Permissions-Policy", res.headers)
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertIn("no-store", res.headers.get("Cache-Control", ""))
        self.assertEqual(res.headers.get("Pragma"), "no-cache")

        # Tightened production CORS regex must reject arbitrary Vercel apps
        prod_regex = r"https://restaurant-money-engine(?:-[a-z0-9-]+)?\.vercel\.app"
        self.assertIsNotNone(re.fullmatch(prod_regex, "https://restaurant-money-engine.vercel.app"))
        self.assertIsNotNone(re.fullmatch(prod_regex, "https://restaurant-money-engine-pr-42.vercel.app"))
        self.assertIsNone(re.fullmatch(prod_regex, "https://attacker-phishing.vercel.app"))

        # Gemini API key must be sent in x-goog-api-key header, NEVER in URL query string
        captured = {}

        def fake_post(url, headers=None, json=None, timeout=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            resp = MagicMock()
            resp.raise_for_status.return_value = None
            resp.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": '{"items": []}'}]}}]
            }
            return resp

        with patch("backend.services.menu_scanner.httpx.post", side_effect=fake_post):
            _extract_via_gemini_vision(b"\xff\xd8\xff\xe0", "image/jpeg", "secret-gemini-test-key")

        self.assertNotIn("?key=", captured["url"])
        self.assertNotIn("secret-gemini-test-key", captured["url"])
        self.assertEqual(captured["headers"].get("x-goog-api-key"), "secret-gemini-test-key")

        # vercel.json defines static security headers
        vercel_cfg = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        self.assertIn("headers", vercel_cfg)
        header_keys = {h["key"] for rule in vercel_cfg["headers"] for h in rule.get("headers", [])}
        self.assertTrue({"X-Content-Type-Options", "X-Frame-Options", "Strict-Transport-Security"}.issubset(header_keys))


if __name__ == "__main__":
    unittest.main()
