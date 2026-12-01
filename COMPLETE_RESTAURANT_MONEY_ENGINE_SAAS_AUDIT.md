# Complete Restaurant Money Engine SaaS Project Audit

**Audit Date:** 2026-12-01  
**Audit Mode:** Strictly Read-Only Comprehensive Codebase & Architecture Audit  
**Repository Root:** `c:\Users\Malik Asasa\Desktop\Restaurant money engine`  
**Git HEAD Inspected:** `8f48909` (`fix(branding): update logo.svg, favicon.ico, apple-touch-icon and OpenGraph meta tags`)  
**Verification Basis:** Direct inspection of every source, SQL, test, and configuration file in the workspace (`.env` and `.env.local` intentionally unread to prevent secret exposure), plus read-only execution of the 106-test mocked unit test suite and Node.js JS syntax validation.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [SaaS Overview](#2-saas-overview)
3. [Product Objectives](#3-product-objectives)
4. [Technology Stack](#4-technology-stack)
5. [Complete Project Structure](#5-complete-project-structure)
6. [Frontend Architecture](#6-frontend-architecture)
7. [Frontend UI Documentation](#7-frontend-ui-documentation)
8. [Frontend File-by-File Analysis](#8-frontend-file-by-file-analysis)
9. [Frontend Functionalities](#9-frontend-functionalities)
10. [Backend Architecture](#10-backend-architecture)
11. [Backend File-by-File Analysis](#11-backend-file-by-file-analysis)
12. [API Documentation](#12-api-documentation)
13. [Database Documentation](#13-database-documentation)
14. [Authentication & Authorization](#14-authentication--authorization)
15. [Multi-Tenant Architecture](#15-multi-tenant-architecture)
16. [Restaurant Business Features](#16-restaurant-business-features)
17. [Money Engine Logic & Formulas](#17-money-engine-logic--formulas)
18. [Analytics & Dashboards](#18-analytics--dashboards)
19. [AI & Automation](#19-ai--automation)
20. [Third-Party Integrations](#20-third-party-integrations)
21. [Subscriptions & Billing](#21-subscriptions--billing)
22. [Admin & Platform Management](#22-admin--platform-management)
23. [Security Audit](#23-security-audit)
24. [Performance & Scalability](#24-performance--scalability)
25. [Testing & Quality](#25-testing--quality)
26. [Deployment & Environment](#26-deployment--environment)
27. [System Architecture](#27-system-architecture)
28. [Complete Workflows](#28-complete-workflows)
29. [Feature Status Matrix](#29-feature-status-matrix)
30. [Bugs & Potential Issues](#30-bugs--potential-issues)
31. [Missing Features](#31-missing-features)
32. [Technical Limitations](#32-technical-limitations)
33. [Verified vs Unverified Information](#33-verified-vs-unverified-information)
34. [Final Technical Summary](#34-final-technical-summary)
35. [Actionable Audit & Improvement Plan (Supabase, Navbar, Responsive Design & Pizza Club Footer)](#35-actionable-audit--improvement-plan-supabase-navbar-responsive-design--pizza-club-footer)
36. [Implementation & Verification Log (Phases 1–5)](#36-implementation--verification-log-phases-15)
37. [Enterprise-Grade SaaS Security Implementation & Verification Report](#37-enterprise-grade-saas-security-implementation--verification-report)
38. [Deployment Fix & Minimal Pizza Club Sargodha Footer Update](#38-deployment-fix--minimal-pizza-club-sargodha-footer-update)

---

## 1. Executive Summary

**Restaurant Money Engine** is a lightweight, zero-framework-frontend, Python Flask + Supabase PostgreSQL multi-tenant restaurant operations and financial intelligence SaaS application, currently branded and deployed for a flagship tenant (**Pizza Club Sargodha**).

The platform delivers **five core operational modules** inside a single-page owner dashboard (`frontend/index.html`) plus **two standalone web applications** for dining-room guests (`frontend/order.html`) and kitchen/hall display screens (`frontend/led.html`):

1. **Financial Health & Prime Cost Cockpit:** Logs daily gross sales, COGS, and labor cost; computes Prime Cost (`COGS + Labor`), Prime Cost %, and `HEALTHY` / `ALERT` / `NO_DATA` status against a 60% target benchmark; plots a 7-day SVG gross sales trend chart.
2. **Kasavana-Smith Menu Engineering Matrix:** Computes Average Contribution Margin (ACM) and 70% Popularity Threshold across menu items and historical sales logs, classifying items into Stars, Plowhorses, Puzzles, and Dogs (with the frontend UI currently displaying 3 categories—All-Stars, Crowd Favorites, and Needs Review—after removing the Puzzles/Hidden Gems container).
3. **Menu Catalog, OCR/Vision Menu Scanner & Recipe Bill-of-Materials (BOM) Costing:** Full menu CRUD, bulk import from menu screenshots/OCR text (via optional Gemini 2.0 Flash Vision API, browser-side Tesseract.js v5 fallback, or deterministic regex parser), and per-dish ingredient BOM costing that auto-recalculates plate `cost_price`.
4. **What-If Profit Simulation Engine:** Interactive sliders for ingredient inflation (`-10%` to `+30%`), menu price changes (`-10%` to `+30%`), and labor rate changes (`-10%` to `+30%`) projecting revised Prime Cost % and Net Prime Margin against trailing daily financial history.
5. **Customer QR Ordering & Live Kitchen Display System (KDS/LED):** Single and bulk (up to 200 tables) QR code generation, mobile-first guest ordering (`order.html`) with server-side price verification, manual Bank Transfer / JazzCash / Easypaisa payment details & transaction reference capture, live customer order tracking with Web Audio chimes, owner order management, and a 3-column auto-polling Kitchen/Hall LED screen (`led.html`).

### Key Audit Takeaways

| Dimension | Assessment |
|---|---|
| **Architectural Maturity** | Clean, modular Flask Blueprint backend + Vanilla ES6 Module frontend + Supabase PostgreSQL schema with RLS migrations. Zero frontend build step. |
| **Test Verification** | **106 / 106** automated Python `unittest` tests pass (`2.779s`, fully mocked Supabase); all 9 frontend JS files pass `node -c` syntax validation. |
| **Critical Security Risks** | **4 Critical / High findings:** (1) Hardcoded production owner credentials + automatic sign-in in `frontend/js/app.js`, `frontend/js/led.js`, and `frontend/led.html`; (2) Supabase JWT passed in URL query parameter (`led.html?r=...&token=...`); (3) Supabase RLS `profiles` `UPDATE`/`INSERT` policies allow authenticated users with direct PostgREST access to modify their own `restaurant_id` and `role`; (4) Shared mutable singleton `supabase` client mutated during `sign_in_with_password()` creates a multi-threaded auth-context race condition. |
| **Critical Functional Bugs** | **5 High-impact bugs:** (1) `NameError` crash in `PUT /api/v1/menu/<item_id>` when updating `description` without `name` (`_unpack_name_and_description` is undefined); (2) `orders.js` calls `loadPaymentSettings()` every 5 seconds during polling, wiping unsaved form input; (3) Puzzles quadrant removed from DOM in `index.html` while still counted in totals, silently hiding high-margin/low-volume dishes; (4) `POST /api/v1/daily-financials` inserts instead of upserting against `UNIQUE(restaurant_id, date)`, causing HTTP 500 on same-day re-submission; (5) Completed QR orders do not flow into `item_sales_logs` or `daily_financials`, leaving Matrix and Financial Health disconnected from live order volume. |
| **SaaS Commercial Readiness** | Multi-tenant schema and API isolation exist, but **billing/subscriptions, payment gateway integration, RBAC enforcement, password reset, multi-user team invites, inventory/waste tracking, and platform super-admin tooling are completely absent**. Additionally, Pizza Club Sargodha branding and UUIDs are hardcoded across HTML/JS files. |

---

## 2. SaaS Overview

- **Product Name:** Restaurant Money Engine (currently white-labeled/branded in UI as **Pizza Club Sargodha — "Taste Never Before..."**).
- **Target Model:** B2B Multi-Tenant Restaurant Operations & Financial Intelligence SaaS.
- **Core Tenancy Unit:** `restaurants` (`UUID` primary key). Each authenticated user (`auth.users`) maps 1:1 to a `profiles` row linking `id -> restaurant_id` and `role`.
- **Deployment Footprint:** Dual-configured for:
  - **Unified Vercel Deployment (Active Production):** `vercel.json` serves both the static frontend (`/frontend/*`) and the Flask WSGI API (`/api/*`, `/health`) via Vercel Python Serverless Function (`api/index.py`) on a single origin (`https://restaurant-money-engine.vercel.app`).
  - **Split Deployment (Legacy/Alternative):** `render.yaml` + `Procfile` configure Flask + Gunicorn on Render, paired with Vercel static hosting for `frontend/`.
  - **Managed Database & Auth:** Supabase (PostgreSQL 14+ with PostgREST and GoTrue Auth).

---

## 3. Product Objectives

Based on verified source code and repository documentation (`README.md`, `backend/services/money_engine.py`, `backend/routes/*.py`, `frontend/index.html`):

1. **Real-Time Prime Cost Control:** Enable restaurant owners to track daily Gross Sales, COGS, and Labor Cost and enforce the hospitality industry guardrail of **Prime Cost <= 60% of Gross Sales**.
2. **Menu Profit Engineering:** Apply the **Kasavana-Smith Menu Engineering Matrix** (Average Contribution Margin vs. 70% Popularity Threshold) to identify high-profit/high-demand champions and low-performing dishes needing repricing or re-engineering.
3. **Portion-Level Cost Accuracy:** Allow operators to construct per-dish Bills of Materials (ingredient recipes) and automatically synchronize calculated food costs into the menu catalog.
4. **Rapid Menu Digitization:** Enable one-step onboarding of printed restaurant menus via screenshot upload (Gemini Vision AI or client-side Tesseract.js OCR) and structured text parsing with an editable review table before batch database insertion.
5. **Financial Scenario Modeling:** Provide an interactive What-If Profit Simulator to test vendor inflation, menu price increases, and wage shifts before making live operational changes.
6. **End-to-End Tabletop QR Ordering & KDS:** Provide zero-app guest QR table ordering with tamper-proof server-side pricing, manual bank/mobile-wallet transfer instructions (tailored for Pakistan: Meezan/HBL, JazzCash/Easypaisa, PKR), live customer order status tracking, and a real-time Kitchen/Hall LED Display board.

---

## 4. Technology Stack

### 4.1 Frontend Stack

| Category | Technology / Version | Notes |
|---|---|---|
| Markup | HTML5 (`index.html`, `order.html`, `led.html`) | Uses native `<dialog>` modals and semantic landmarks |
| Styling | Vanilla CSS3 (`style.css`, `order.css`) | CSS Custom Properties (`:root` design tokens), CSS Grid & Flexbox; no preprocessors |
| Scripting | Vanilla ES6 Modules (`type="module"`) | Zero bundler (no Vite/Webpack), zero framework (no React/Vue), zero `package.json` |
| QR Generation | `qrcode-generator@1.4.4` (vendored locally) | `frontend/js/vendor/qrcode.min.js` (20.8 KB), rendered to HTML5 `<canvas>` |
| Browser OCR (Fallback) | `tesseract.js@5` (lazy-loaded from jsDelivr CDN) | Loaded dynamically in `frontend/js/menu.js#L351` only if server Vision API returns 0 items |
| Charts | Custom inline SVG generator | Hand-coded bar + smooth cubic Bezier trend line + interactive tooltip in `dashboard.js` |
| Audio Alerts | Browser Web Audio API + Vibration API | Synthesized sine-wave tones in `orders.js`, `led.js`, and `customer-order.js` |

### 4.2 Backend Stack

| Category | Declared Dependency (`requirements.txt`) | Installed in `.venv` (Python 3.14.7) | Usage |
|---|---|---|---|
| Web Framework | `Flask>=3.0.0` | `Flask 3.1.3` (`Werkzeug 3.1.9`) | App factory (`backend/app.py`), Blueprints |
| CORS | `Flask-Cors>=4.0.0` | `flask-cors 6.0.5` | Origin allow-list enforcement |
| Env Loader | `python-dotenv>=1.0.0` | `python-dotenv 1.2.4` | Loads root `.env` via `pathlib` |
| WSGI Server | `gunicorn>=21.2.0` | `gunicorn 26.2.0` | Used in `Procfile` and `render.yaml` |
| Supabase SDK | `supabase==2.13.0` | `supabase 2.13.0` (`postgrest 0.19.3`, `gotrue 2.12.4`) | All Auth & DB operations over HTTPS |
| PostgreSQL Driver | `psycopg2-binary>=2.9.10` | `psycopg2-binary 2.9.13` | **Unused in runtime code** (zero imports) |
| HTTP Client | *(Undeclared — transitive)* | `httpx 0.28.1` | Imported directly in `errors.py` and `menu_scanner.py` |
| JWT Library | *(Undeclared — transitive)* | `PyJWT 2.15.1` | Imported directly in `supabase_client.py` |

### 4.3 Database & Infrastructure

| Layer | Technology | Configuration Files |
|---|---|---|
| Database | Supabase PostgreSQL 14+ | `database/schema.sql`, `database/migrations/001..005*.sql` |
| Authentication | Supabase GoTrue Auth (Email/Password JWT) | `backend/routes/auth.py`, `backend/middleware/auth.py` |
| Production Hosting | Vercel (Static + Python Serverless) | `vercel.json`, `api/index.py` |
| Alternate API Hosting | Render (Python Web Service + Gunicorn) | `render.yaml`, `Procfile` |
| Vision AI (Optional) | Google Gemini 2.0 Flash REST API | `backend/services/menu_scanner.py` (requires `GEMINI_API_KEY` or `GOOGLE_API_KEY`) |

---

## 5. Complete Project Structure

Below is the verified complete file inventory of the workspace (excluding `.git/`, `.venv/`, `__pycache__/`, and `.vercel/`).

```text
Restaurant money engine/
├── .env                                    # Local env secrets (251 B) — UNREAD per read-only security rules; gitignored
├── .env.example                            # Environment variable template (649 B)
├── .env.local                              # Vercel/local env overrides (1,375 B) — UNREAD per read-only security rules; gitignored
├── .gitignore                              # Ignores Python artifacts, .venv, .env*, .vercel, logs (291 B)
├── Procfile                                # Gunicorn start command for Render/Heroku (63 B)
├── README.md                               # Project documentation & setup/deploy guide (7,822 B; partially outdated)
├── render.yaml                             # Render Blueprint IaC for Python web service (747 B)
├── requirements.txt                        # Root Python dependencies (110 B; identical to backend/requirements.txt)
├── vercel.json                             # Vercel v2 rewrites: /api/* & /health -> api/index.py; /* -> frontend/* (304 B)
│
├── api/
│   └── index.py                            # Vercel serverless WSGI entrypoint exporting Flask `app` (55 B)
│
├── backend/
│   ├── app.py                              # Flask app factory, CORS, security headers, static & root routes (2,953 B)
│   ├── config.py                           # Pathlib .env loader, Config class, production SECRET_KEY validator (3,757 B)
│   ├── requirements.txt                    # Backend Python dependencies (110 B)
│   ├── middleware/
│   │   ├── __init__.py                     # Exports `require_auth` (59 B)
│   │   ├── auth.py                         # Fail-closed JWT verification & profile/tenant resolution (3,792 B)
│   │   ├── errors.py                       # Unified 500/503 DB error masking & connectivity classifier (1,015 B)
│   │   └── tenant.py                       # `current_restaurant_id()` guard & `TenantContextError` (763 B)
│   ├── routes/
│   │   ├── __init__.py                     # Registers all 7 Flask Blueprints (950 B)
│   │   ├── auth.py                         # /api/v1/auth: signup, login, me (9,649 B)
│   │   ├── engine.py                       # /api/v1/daily-financials (GET/POST), /api/v1/menu-matrix (GET) (6,735 B)
│   │   ├── health.py                       # /health public health check (425 B)
│   │   ├── menu.py                         # /api/v1/menu CRUD, scan, bulk import, recipe BOM (20,042 B)
│   │   ├── orders.py                       # /api/v1/public/* (QR menu/order/track/LED) & /api/v1/orders/* (23,821 B)
│   │   └── simulation.py                   # /api/v1/simulation/run what-if profit modeler (3,725 B)
│   └── services/
│       ├── __init__.py                     # Exports supabase & money_engine functions (321 B)
│       ├── menu_scanner.py                 # Regex OCR parser + Gemini 2.0 Flash Vision extraction (13,836 B)
│       ├── money_engine.py                 # Prime Cost, Kasavana-Smith Matrix, Recipe Cost, Profit Simulation (9,232 B)
│       ├── supabase_client.py              # Singleton Supabase client + opaque key (sb_secret_*) adapter (2,501 B)
│       └── validation.py                   # Strict finite number & non-empty string validators (1,485 B)
│
├── database/
│   ├── schema.sql                          # Consolidated schema for migrations 001–004 (18,004 B; missing 005!)
│   ├── seed_demo_data.py                   # Demo seeder/cleaner for "L'Osteria Downtown" (9,119 B)
│   └── migrations/
│       ├── 001_core_schema.sql             # Core 5 tables, indexes, menu price sync trigger (6,463 B)
│       ├── 002_recipes.sql                 # `recipes` table & updated_at trigger (1,385 B)
│       ├── 003_row_level_security.sql      # `current_restaurant_id()` + RLS on 6 core tables (8,312 B)
│       ├── 004_customer_orders.sql         # `orders` & `order_items` tables, trigger & RLS (4,084 B)
│       └── 005_payment_details.sql         # Adds `payment_details JSONB` column to `restaurants` (299 B)
│
├── frontend/
│   ├── index.html                          # Owner Financial Cockpit SPA (5 tabs, 7 modals, footer) (46,621 B)
│   ├── order.html                          # Guest mobile-first QR menu, cart & order tracker (7,457 B)
│   ├── led.html                            # Kitchen / Hall Live LED Display (3-column KDS board) (4,103 B)
│   ├── favicon.ico                         # Multi-size favicon (17,960 B)
│   ├── apple-touch-icon.png                # 180x180 iOS touch icon (47,288 B)
│   ├── assets/
│   │   ├── logo.png                        # Pizza Club circular logo raster PNG (705,218 B)
│   │   └── logo.svg                        # SVG wrapper embedding base64 PNG (940,734 B!)
│   ├── css/
│   │   ├── style.css                       # Warm restaurant theme design system & dashboard styles (31,651 B)
│   │   └── order.css                       # Guest ordering, QR panel, live orders & LED KDS styles (17,043 B)
│   └── js/
│       ├── api.js                          # Unified fetch client, localStorage session, toasts, currency (5,351 B)
│       ├── app.js                          # App bootstrap, tabs, health poll, auth modal, auto-login (10,964 B)
│       ├── customer-order.js               # Guest QR menu, cart, checkout, payment info, live tracking (25,112 B)
│       ├── dashboard.js                    # Prime cost KPIs, gauge, SVG 7-day sales chart, daily form (14,981 B)
│       ├── led.js                          # Live LED/KDS board polling, auto-login, optimistic actions (15,384 B)
│       ├── matrix.js                       # Kasavana-Smith quadrant rendering, sorting, category/tab filters (10,175 B)
│       ├── menu.js                         # Menu table CRUD, screenshot/OCR scanner, Recipe BOM modal (26,939 B)
│       ├── orders.js                       # Owner live orders, single/bulk QR generator, payment settings (18,246 B)
│       ├── simulation.js                   # What-if sliders, local preview + debounced backend simulation (6,039 B)
│       └── vendor/
│           └── qrcode.min.js               # Vendored qrcode-generator@1.4.4 library (20,768 B)
│
├── scripts/                                # Empty directory (0 files)
│
└── tests/
    ├── fixtures/
    │   └── pizza_club_sargodha_menu.txt    # 50-item OCR menu test fixture (3,183 B)
    ├── test_menu_scan.py                   # 4 tests: OCR parser, scan API, bulk import, no hardcoded menu
    ├── test_migrations.py                  # 11 tests: static SQL regex checks on migrations 001-003 & seed UUIDs
    ├── test_orders.py                      # 30 tests: public menu, server pricing, rate limit, LED, payments
    ├── test_phase1_remediation.py          # 37 tests: fail-closed auth, tenant isolation, recipe ownership, config
    ├── test_phase2.py                      # 6 tests: prime cost, matrix math, opaque Supabase keys
    ├── test_phase3.py                      # 6 tests: recipe costing, simulation math, menu CRUD
    ├── test_phase4_auth_and_live_frontend.py # 6 tests: signup/login/daily GET, no DEMO_STORE check
    └── test_phase5_production.py           # 6 tests: Gunicorn factory, security headers, CORS, debug off
```

**Notable Missing Directories/Files:** No `.github/workflows/` (CI/CD), no `Dockerfile`/`docker-compose.yml`, no `package.json`, no frontend test suite, no database migration runner (migrations are manual SQL scripts), and `scripts/` is empty.

---

## 6. Frontend Architecture

### 6.1 Architectural Pattern
- **Multi-Page + Tabbed SPA Hybrid:** Three independent HTML entry points (`index.html`, `order.html`, `led.html`) with no client-side history router.
  - `index.html` operates as a 5-tab SPA (`tab-overview`, `tab-matrix`, `tab-recipes`, `tab-simulation`, `tab-orders`) coordinated by `js/app.js` importing five singleton ES6 domain modules (`dashboard`, `matrix`, `menu`, `orders`, `simulation`) and the shared `api` client.
  - `order.html` is a standalone, unauthenticated mobile-first ordering app (`js/customer-order.js`) parametrized by URL query string `?r=<restaurant_uuid>&t=<table_number>`.
  - `led.html` is a standalone Kitchen/Hall Display board (`js/led.js`) parametrized by `?r=<restaurant_uuid>&token=<jwt>&mode=<kitchen|...>`.
- **Zero Build Pipeline:** Native browser `<script type="module">` loading. No TypeScript, no JSX, no transpilation, no minification or bundling (aside from vendored `qrcode.min.js`).

### 6.2 API Base URL Resolution
Each standalone entry resolves the backend base URL independently:
- `frontend/js/api.js#L5-L18`: Checks `window.__ENV__.API_BASE_URL` -> `localStorage.getItem("rme_api_base_url")` (ignoring legacy `onrender.com` values) -> if `localhost`/`127.0.0.1` and port != `5000`, defaults to `http://127.0.0.1:5000`; otherwise uses same-origin `""` (relies on Vercel rewrites or Flask static serving).
- `frontend/js/customer-order.js#L10-L13` and `frontend/js/led.js#L12-L15`: Use a simpler check (if `localhost`/`127.0.0.1` and port != `5000`, use `http://127.0.0.1:5000`, else `""`). They do **not** check `window.__ENV__` or `rme_api_base_url`.

### 6.3 State Management & Persistence
- **In-Memory Singleton Objects:** Each ES module holds a plain mutable `.state` object (`dashboard.state`, `matrix.state`, `menu.state`, `orders.state`, `simulation.state`, plus file-scoped `state` in `customer-order.js` and `led.js`).
- **Browser Storage (`localStorage` & `sessionStorage`):**
  - `localStorage["rme_auth_token"]`: Supabase access JWT.
  - `localStorage["rme_auth_user"]`: JSON `{ id, email, role }`.
  - `localStorage["rme_auth_restaurant"]`: JSON `{ id, name, currency }`.
  - `localStorage["rme_api_base_url"]`: Optional custom API override.
  - `sessionStorage["rme_explicit_signout"]`: `"1"` suppresses `autoConnectDefaultWorkspace()` after manual sign-out.
  - `localStorage["rme_cart_<restaurantId>"]`: Guest shopping cart `{ [menu_item_id]: quantity }`.
  - `localStorage["rme_last_order_<restaurantId>"]`: Active guest `order_id` for reload auto-resume.
  - `localStorage["rme_customer_name"]`: Remembered diner name.
- **Cross-Module Event Bus:** Single `window` custom event `rme:unauthorized` dispatched by `api.js` on HTTP 401 (excluding `/api/v1/auth/*`), caught by `app.js` to clear session, reset all views, and open `#auth-modal`. Direct module imports handle cross-tab refreshes (`menu.js` imports `matrix` to refresh matrix after CRUD/recipe/bulk changes; `simulation.js` imports `dashboard` for local preview baseline).

### 6.4 Design System & Styling
- **Theme:** Warm Restaurant Palette defined via CSS Custom Properties in `frontend/css/style.css#L1-L34`:
  - Canvas: `#F7F1E5` (warm cream), Surface/Cards: `#FFFFFF`, Hover: `#FDFBF7`
  - Header/Footer/Accent: `#7D0A0A` (deep maroon), Brand Red: `#D3131A`, Brand Gold: `#F5B82E`
  - Primary Text: `#3B120C` (espresso brown), Muted: `#6E6259`, Dim: `#8C8077`, Borders: `#E8DFD1`
  - Semantic Status: Emerald `#16A34A` (Healthy/Gain), Rose `#DC2626` (Alert/Loss), Amber `#B45309` / `#FEF08A` (Pending/Medium)
- **Typography:** System UI sans-serif stack (`-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif`); monospace for bank/wallet account numbers.
- **Responsive Breakpoints:**
  - `1024px`: Financial Health benchmarks grid collapses from 4 columns to 2 columns.
  - `960px`: LED KDS board collapses from 3 columns to 1 column.
  - `900px`: 2-column dashboard grids, simulation sliders grid, and 3-column global footer collapse to 1 column.
  - `768px`: Navbar logo scales from `50px`/`48px` to `42px`.
  - `640px`: Matrix card grid and benchmarks grid collapse to 1 column.

---

## 7. Frontend UI Documentation

### 7.1 `frontend/index.html` — Owner Financial Cockpit (916 lines)

| UI Section / Modal | DOM ID | Purpose & Key Elements |
|---|---|---|
| **Sticky App Header** | `.app-header` | Circular Pizza Club logo (`assets/logo.png?v=3`), title `"Pizza Club"`, subtitle `"Taste Never Before..."`, active restaurant pill (`#btn-open-branch-modal`), Account/Sign In button (`#btn-open-auth-modal`), live API health pill (`#btn-refresh-health`). |
| **Navigation Bar** | `.nav-tabs` | 5 tab buttons switching `.tab-panel.active`: Financial Health, Menu Matrix, Recipe & Plate Costing, Profit Simulation Engine, Orders & QR Menu. |
| **Tab 1: Financial Health** | `#tab-overview` | 4 KPI cards (`#kpi-sales`, `#kpi-cogs`, `#kpi-labor`, `#kpi-prime`), Prime Cost % Gauge Banner (`#kpi-prime-pct`, `#prime-status-badge`, `#prime-gauge-fill` with 60% vertical benchmark marker), 7-Day Gross Sales SVG Trend Chart (`#sales-chart-container`, `#chart-7d-avg`, `#chart-total-7d`), Daily Financial Reconciliation form (`#daily-financials-form`), and static Operating Benchmarks Footer (4 guardrail cards: Prime Cost <=60%, Food Cost 28–32%, Labor 25–28%, Net Profit 15–22%). |
| **Tab 2: Menu Matrix** | `#tab-matrix` | Category dropdown (`#matrix-category-filter`), Refresh button (`#btn-refresh-matrix`), 3 benchmark chips (`#matrix-acm-val`, `#matrix-vol-val`, `#matrix-total-items`), 4 quadrant switcher tabs (`All Dishes`, `All-Stars`, `Crowd Favorites`, `Needs Review`), and 3 stacked quadrant card grids (`#quadrant-stars-list`, `#quadrant-plowhorses-list`, `#quadrant-dogs-list`). **Note:** Puzzles (`#quadrant-puzzles-list`) was removed from HTML. |
| **Tab 3: Recipe & Plate Costing** | `#tab-recipes` | Category filter (`#menu-category-filter`), search input (`#menu-search-input`), Scan Menu Screenshot button (`#btn-open-scan-menu-modal`), `+ New Menu Item` button (`#btn-open-add-menu-modal`), active dish count (`#menu-total-count`), 7-column data table (`#menu-table-body`) with Recipe, Edit, and Delete row actions. |
| **Tab 4: Profit Simulation** | `#tab-simulation` | Reset Sliders button (`#btn-reset-simulation`), 3 range sliders (`#slider-inflation`, `#slider-price`, `#slider-labor`; range `-10` to `+30`, step `1`), hero projected margin delta card (`#sim-hero-delta`, `#sim-hero-sub`), and Baseline vs Projected 5-row comparison table. |
| **Tab 5: Orders & QR Menu** | `#tab-orders` | Left column: Single Table QR generator (`#qr-table-number`, `#btn-generate-qr`, `#qr-canvas`, copy/download/print actions), Bulk Table QR Sheet generator (`#qr-bulk-from` to `#qr-bulk-to`), Bank & Wallet Payment Details form (`#payment-settings-form` with 8 fields). Right column: Live Orders feed (`#orders-list`), pending badge (`#orders-pending-count`), Kitchen Screen & Live LED Screen launchers, status filter dropdown, refresh button. |
| **Modal: Add Menu Item** | `#add-menu-modal` | Form `#add-menu-form` (name, category with 14-item `<datalist>`, selling price, initial plate cost, optional description). |
| **Modal: Edit Menu Item** | `#edit-menu-modal` | Form `#edit-menu-form` (hidden ID, name, category, selling price, plate cost, description). Invoked from both Menu table and Matrix cards. |
| **Modal: Scan Menu Screenshot** | `#scan-menu-modal` | Image file picker with preview, optional/auto-filled OCR textarea, Extract button, Editable Review Table (`#scan-review-rows`) with per-row checkbox, editable inputs, add/remove row, and batch Save button (`#btn-save-scanned-menu`). |
| **Modal: Recipe BOM** | `#recipe-modal` | Dynamic ingredient rows (`#recipe-ingredients-rows`: name, qty, unit, unit cost, live subtotal, remove button), Add Ingredient button, live total plate cost & portion margin summary bar, Save Recipe button. |
| **Modal: Account Auth** | `#auth-modal` | Toggle between Sign In (`#btn-mode-login`) and Create Restaurant Account (`#btn-mode-signup`), restaurant name (signup only), email, password, Sign Out (`#btn-clear-token`), Submit. |
| **Modals: Legal** | `#modal-privacy-policy`, `#modal-terms-of-service` | Static Privacy Policy and Terms of Service dialogs opened from footer legal links. |
| **Global App Footer** | `.app-footer` | 3-column dark maroon footer: Brand/description, Platform Module jump links, System Status (hardcoded static Operational/RLS/PKR + hardcoded Pizza Club Sargodha KDS link), and centered bottom bar with copyright + inline Privacy Policy / Terms of Service links. |

### 7.2 `frontend/order.html` — Guest QR Ordering App (142 lines)
- **Sticky Header (`.co-header`):** Restaurant logo/name (`#co-restaurant-name`), table badge (`#co-table-badge`), live search bar (`#co-search`), horizontally scrollable category chip bar (`#co-categories`).
- **Active Order Bar (`#co-active-order-bar`):** Sticky dark espresso strip with pulsing green dot, order code, status pill, and `Track Order →` button when a guest minimizes the tracking modal.
- **Menu Grid (`#co-menu`):** Category-grouped responsive item cards with dish name, description, price, and `+ Add` / `− qty +` stepper controls.
- **Sticky Cart Bar (`#co-cart-bar`):** Fixed bottom red bar displaying total item count and running subtotal.
- **Cart & Checkout Modal (`#co-cart-modal`):** Cart item list with inline steppers, total row, and checkout form (`Your Name *`, `Table Number`, `Phone Number`, `Payment Method *` [Cash, Card, JazzCash/Easypaisa, Bank Transfer], conditional `#co-payment-info` with copyable bank/wallet details + optional `Transaction ID / Reference`, `Special Instructions`).
- **Order Confirmation & Tracking Modal (`#co-success-modal`):** 8-char order code, table/payment/status badges, confirmation status banner, 4-step progress tracker (`Placed` -> `Accepted` -> `Preparing` -> `Ready`), placed/updated/elapsed live clock, itemized receipt, `Back to Menu`, `Refresh Status`, and `Order More` buttons.

### 7.3 `frontend/led.html` — Live Kitchen / Hall LED Board (92 lines)
- **Header (`.led-header`):** Logo, restaurant name, sync status line (`#led-sync-status`), live digital clock (`#led-clock`), `Kitchen Access` auth toggle button, `Mode: Kitchen (Items)` / `Mode: Hall LED (Table Only)` toggle, `Sound: ON/OFF` toggle, `Fullscreen` toggle.
- **3-Column Kanban Grid (`.led-grid`):**
  1. `🔔 New Orders` (`pending`)
  2. `👨‍🍳 Accepted & Preparing` (`accepted`, `preparing`)
  3. `✅ Ready to Serve` (`ready`)
- **Kitchen Staff Sign-In Modal (`#led-auth-modal`):** Username/Email & Password form with show/hide toggle (`👁️`/`🙈`). **Security Finding:** Pre-populated with hardcoded owner credentials in `value="..."` attributes (`led.html#L72,L77`).

---

## 8. Frontend File-by-File Analysis

| File Path | Lines | Purpose | Key Exports / Functions | State & Storage | API Calls | Notable Issues |
|---|---|---|---|---|---|---|
| `frontend/index.html` | 916 | Owner Cockpit UI shell | N/A (entry loads `js/app.js`) | DOM state | Via ES modules | Hardcoded Pizza Club branding, hardcoded tenant UUID in footer KDS link (`L891`), initial gauge width hardcoded `59%` (`L123`), missing `#quadrant-puzzles-list` & `#prime-gauge-pointer`, `$` default placeholders before JS hydration. |
| `frontend/order.html` | 142 | Guest QR menu & checkout UI | N/A (entry loads `js/customer-order.js`) | DOM state | Via `customer-order.js` | Hardcoded Pizza Club title/meta/fallback text before API hydration. |
| `frontend/led.html` | 92 | Kitchen/Hall LED display UI | N/A (entry loads `js/led.js`) | DOM state | Via `led.js` | **CRITICAL:** Hardcoded owner email & password in HTML input `value` attributes (`L72, L77`). |
| `frontend/js/api.js` | 214 | HTTP client, session manager, toasts, currency formatter | `api` (`ApiService`), `EMPTY_STATE`, `showToast`, `formatCurrency` | `token`, `user`, `restaurant` in `localStorage` | Generic `GET/POST/PUT/DELETE` with Bearer JWT | **XSS Risk:** `showToast` (`L194-197`) inserts `message` via unsanitized `innerHTML`. JWT stored in `localStorage`. |
| `frontend/js/app.js` | 351 | App initializer, tabs, health check, auth modal | `initializeSession`, `autoConnectDefaultWorkspace`, `reloadAllModules`, `setupTabs`, `setupHealthCheck`, `setupAuthModal` | `mode` (`login`/`signup`), `sessionStorage.rme_explicit_signout` | `GET /health`, `GET /api/v1/auth/me`, `POST /api/v1/auth/login`, `POST /api/v1/auth/signup` | **CRITICAL:** Hardcoded owner credentials (`L28-29`) + silent auto-login on page load (`L31-58`). Signup hardcodes `currency: "PKR"` (`L311`) with no selector. Health poll runs forever without cleanup (`30s`). |
| `frontend/js/dashboard.js` | 408 | Financial Health KPIs, gauge, SVG chart, daily form | `dashboard` (`init`, `reset`, `bindEvents`, `loadFinancials`, `render`, `renderSalesChart`, `handleLogFinancials`) | `state.financials`, `state.history` | `GET /api/v1/daily-financials`, `POST /api/v1/daily-financials` | References non-existent `#prime-gauge-pointer` (`L87`). `NO_DATA` renders red `status-alert` badge (`L101`). Error toast hardcodes `"$0"` even for PKR (`L376`). Tooltip uses `innerHTML` with formatted dates/numbers. |
| `frontend/js/matrix.js` | 270 | Kasavana-Smith Matrix rendering & dish quick-edit | `matrix` (`init`, `reset`, `bindEvents`, `loadMatrix`, `render`, `renderQuadrant`), `openEditDishModal`, `escapeHtml` | `state.data`, `activeCategory`, `activeQuadrant` | `GET /api/v1/menu-matrix` | **Logic Bug:** `allItemsCount` (`L102-106`) includes `puzzles`, but `#quadrant-puzzles-list` does not exist in DOM so Puzzle items vanish while inflating total counts. Always prefixes `+` before margin (`L197`) even if negative. Matrix Simulator button (`L240`) only switches tabs without passing the selected dish. |
| `frontend/js/menu.js` | 691 | Menu CRUD, Screenshot/OCR scanner, Recipe BOM costing | `menu` (`loadMenu`, `render`, `handleCreateItem`, `openEditModal`, `handleUpdateItem`, `deleteItem`, `runMenuScan`, `_runBrowserOcrIfNeeded`, `saveScannedMenu`, `openRecipeModal`, `saveRecipe`) | `items`, `selectedItem`, `recipeIngredients`, `scannedItems`, `selectedScanImageBase64`, filters | `GET/POST /api/v1/menu/`, `PUT/DELETE /api/v1/menu/<id>`, `POST /api/v1/menu/scan`, `POST /api/v1/menu/bulk`, `GET/POST /api/v1/menu/<id>/recipe` | Loads `tesseract.js@5` from CDN without SRI (`L351`). Delete permanently deletes (`?permanent=true`, `L303`), bypassing soft-delete archive. Negative margins display `+-Rs. X` (`L184, L641`). Est. cost fallback `34%` (`L411`) differs from backend `32%`. Re-rendering recipe rows after deleting a row loses unsaved edits in other rows because `input` listeners don't sync back to `state.recipeIngredients` (`L599-604`)! |
| `frontend/js/simulation.js` | 200 | What-If profit sliders & forecast table | `simulation` (`init`, `reset`, `bindEvents`, `resetSliders`, `computeLocalPreview`, `runSimulation`, `renderMetrics`) | `inflationPct`, `pricePct`, `laborPct`, `debounceTimer`, `currentResult` | `POST /api/v1/simulation/run` (300ms debounce) | **Data Mismatch:** `computeLocalPreview()` uses 1-day `dashboard.state.financials`, then 300ms later backend replaces it with summed trailing-30-day `daily_financials`, causing jarring jumps. Labels say "Monthly" regardless of how many days exist in DB. |
| `frontend/js/orders.js` | 485 | Owner live orders, QR code generator (single/bulk), payment settings | `orders` (`loadOrders`, `render`, `setStatus`, `loadPaymentSettings`, `savePaymentSettings`, `generateQr`, `printQr`, `printBulkQr`, `openLedBoard`, `beep`) | `items`, `knownIds`, `firstLoadDone`, `filter`, `timer`, `qrUrl` | `GET /api/v1/orders?limit=100`, `PUT /api/v1/orders/<id>/status`, `GET/PUT /api/v1/orders/payment-settings` | **BUG:** `loadOrders()` calls `startPolling()` (`L146`), which re-runs `loadPaymentSettings()` every 5s, overwriting unsaved form edits! **SECURITY:** `openLedBoard()` appends `&token=<JWT>` in URL query string (`L399`). Safe DOM construction (`node()`/`textContent`, no `innerHTML`). |
| `frontend/js/customer-order.js` | 740 | Public guest QR menu, cart, checkout, live order tracking | `loadMenu`, `renderMenu`, `placeOrder`, `showSuccess`, `setStatus`, `startTracking`, `resumeTrackedOrder`, `notifyCustomerChime`, `renderPaymentInfo` | `restaurant`, `items`, `cart`, `category`, `search`, timers, `audioCtx` + `localStorage` | `GET /api/v1/public/restaurants/<id>/menu`, `POST /api/v1/public/restaurants/<id>/orders`, `GET /api/v1/public/orders/<id>` | **BUG:** Closing `#co-success-modal` (`L687-693`) stops `trackTimer`, freezing `#co-active-order-bar` status until user clicks `Track Order ->`. Safe DOM construction (`textContent`, zero `innerHTML`). Does not honor `window.__ENV__.API_BASE_URL`. |
| `frontend/js/led.js` | 444 | Live Kitchen/Hall LED KDS board | `fetchBoard`, `renderBoard`, `setOrderStatus`, `tryAutoConnect`, `buildKitchenActions`, `playChime` | `orders`, `knownPending`, `knownReady`, `showItems`, `soundEnabled`, `token`, `lastBoardSignature` | `GET /api/v1/public/restaurants/<id>/led`, `POST /api/v1/auth/login`, `PUT /api/v1/orders/<id>/status` | **CRITICAL:** Hardcoded owner credentials (`L24-25`) + automatic sign-in (`L83-107`, `L434`) allow anyone with the LED URL to mutate order statuses! Reads JWT from URL `?token=` without scrubbing browser URL (`L10`). Unused `initialMode` variable (`L8`) never toggles `state.showItems` when `?mode=kitchen` is passed. Safe DOM construction (zero `innerHTML`). |
| `frontend/js/vendor/qrcode.min.js` | 8 | Local QR encoder (`qrcode-generator@1.4.4`) | Global `window.qrcode` | Stateless | None | Contains dangling `//# sourceMappingURL=/sm/...` comment (`L8`) causing 404 in DevTools. |
| `frontend/css/style.css` | 1,609 | Main warm theme stylesheet | CSS custom properties & layout classes | N/A | N/A | Duplicate `.matrix-stats-bar` block (`L528-540`). Unused `.auth-chip` classes (`L185-206`). |
| `frontend/css/order.css` | 439 | Guest ordering, QR panel, Live orders & LED KDS styles | Component & KDS styles | N/A | N/A | Redefines `.navbar-logo` (`L21-39`), overriding `style.css` across all 3 pages. `.co-active-order-bar` hardcodes `top: 98px` (`L394`) which may misalign depending on header height. |
| `frontend/assets/logo.svg` | 9 | Brand favicon / SVG emblem | Embedded base64 PNG inside SVG circle | N/A | N/A | **Performance Issue:** `940.7 KB` SVG file because it embeds a full 705 KB PNG as base64. |

---

## 9. Frontend Functionalities

### 9.1 Real User Interactions & Workflows Verified in Code

1. **Session Bootstrap & Account Switching (`app.js`):**
   - On `DOMContentLoaded`, checks `localStorage["rme_auth_token"]`.
   - If authenticated, calls `GET /api/v1/auth/me` to validate session and hydrate tenant name/currency, then runs `Promise.all` across all 5 modules.
   - If unauthenticated and `sessionStorage["rme_explicit_signout"] !== "1"`, silently calls `autoConnectDefaultWorkspace()` using hardcoded Pizza Club Sargodha credentials.
   - Clicking `Account` or the Restaurant Pill opens `#auth-modal` supporting Sign In, Create Restaurant Account (signup), and Sign Out.
2. **Daily Financial Entry & 7-Day Trend Visualization (`dashboard.js`):**
   - Form validates `gross_sales > 0` client-side (HTML `min="1"` and JS guard), disables submit button during flight, posts to `/api/v1/daily-financials`, resets form, and reloads metrics + 7-day SVG chart.
   - SVG chart renders responsive bars + cubic Bezier trend line + hover/touch tooltips showing daily Sales, COGS %, Labor %, and Prime Cost % pill.
3. **Menu Matrix Inspection & Inline Quick-Edit (`matrix.js`):**
   - Dynamically populates category filter from loaded items; sorts cards naturally (`localeCompare(..., { numeric: true })` so `Deal-1, Deal-2, ..., Deal-10` appear sequentially); filters by quadrant tab; allows editing price/cost via `#edit-menu-modal` directly from any matrix card, or jumping to the Profit Simulation tab.
4. **Menu CRUD, Screenshot/OCR Scanning & Recipe BOM (`menu.js`):**
   - Live client-side search across name, category, and description + category dropdown filtering.
   - Screenshot scan converts image via `FileReader.readAsDataURL`, sends to `/api/v1/menu/scan`; if 0 items returned and no text was pasted, lazy-loads `tesseract.js@5` in-browser, extracts OCR text, and re-submits to `/api/v1/menu/scan`. Displays an editable checkbox table where users modify names, categories, prices, estimated costs, and descriptions before bulk-saving to `/api/v1/menu/bulk`.
   - Recipe modal fetches BOM rows from `/api/v1/menu/<id>/recipe`, computes live row subtotals and total plate cost/margin on every keystroke, and persists via `POST /api/v1/menu/<id>/recipe`.
5. **Interactive What-If Profit Simulation (`simulation.js`):**
   - Dragging any of the 3 sliders updates percentage labels and runs instant `computeLocalPreview()`, followed by a 300ms debounced `POST /api/v1/simulation/run`. `Reset Sliders` restores all sliders to `0%`.
6. **QR Code Generation, Payment Settings & Live Order Processing (`orders.js`):**
   - Generates single-table or general QR codes to HTML5 `<canvas>` via local `qrcode.min.js`; supports Copy Link, Download PNG, single Print popup, and Bulk Print Sheet (up to 200 tables in a 4-column printable grid).
   - Saves Bank Transfer and JazzCash/Easypaisa details via `PUT /api/v1/orders/payment-settings`.
   - Polls `GET /api/v1/orders?limit=100` every 5 seconds when tab is visible; detects newly arrived `pending` orders to show toast + Web Audio beep; supports optimistic 0ms status transitions (`pending -> accepted -> preparing -> ready -> completed` or `cancelled`) with rollback on API error.
7. **Guest QR Ordering & Live Tracking (`customer-order.js`):**
   - Validates UUID `r` query param, fetches active menu (no cost data), restores cart from `localStorage`, supports multi-term search + category chips + quantity steppers (`1..50`), displays copyable restaurant bank/wallet account details when `bank_transfer` or `easypaisa_jazzcash` is selected, submits only `{ menu_item_id, quantity }` plus customer fields, handles `409 ITEMS_UNAVAILABLE` by refreshing menu, and polls `/api/v1/public/orders/<id>` every 2.5s with distinct audio chimes + vibration patterns per status change.
8. **Kitchen / Hall Live LED Screen (`led.js`):**
   - Polls `/api/v1/public/restaurants/<id>/led` every 3s with signature-based DOM diffing (`id:status`) to prevent UI flicker; updates live wall clock and per-order elapsed timers every 1s; plays distinct chimes for new `pending` (`880Hz`) and `ready` (`1046Hz`) orders; supports toggling item visibility (Kitchen vs Hall mode), sound, fullscreen, and optimistic kitchen action buttons (`Accept`, `Start Preparing`, `Mark Ready`, `Mark Completed`, `Reject/Cancel`).

---

## 10. Backend Architecture

### 10.1 Application Pattern
- **Framework:** Python Flask (`backend/app.py`) structured around the **Application Factory Pattern** (`create_app(config_class=Config)`).
- **Entry Points:**
  - `api/index.py`: Imports `create_app` from `backend.app` and exposes module-level `app = create_app()` for Vercel Python Serverless Functions.
  - `backend/app.py`: Exposes module-level `app = create_app()` (used by tests and `python -m backend.app`) and supports Gunicorn factory invocation `gunicorn "backend.app:create_app()"` (`Procfile`, `render.yaml`).
  - **Note on Module Import Side Effect:** Because `backend/app.py#L73` executes `app = create_app()` at import time, importing `create_app` in `api/index.py` actually instantiates the Flask app **twice** (once on `import backend.app`, and again in `api/index.py#L2`).
- **Static File Serving:** Flask configures `static_folder=str(Config.ROOT_DIR / "frontend")` with `static_url_path=""` (`backend/app.py#L14-L18`), enabling Flask itself to serve `index.html`, `order.html`, `led.html`, CSS, JS, and assets during local development, while Vercel serves `/frontend/*` directly via `vercel.json`.
- **Blueprint Organization (`backend/routes/__init__.py`):**
  1. `health_bp` (`/health`)
  2. `auth_bp` (`/api/v1/auth`)
  3. `engine_bp` (`/api/v1`)
  4. `menu_bp` (`/api/v1/menu`)
  5. `public_bp` (`/api/v1/public`)
  6. `orders_bp` (`/api/v1/orders`)
  7. `simulation_bp` (`/api/v1/simulation`)
- **Cross-Cutting Middleware & Error Handling:**
  - Startup guard: `validate_production_config(config_class)` refuses to start in production if `SECRET_KEY` is missing, `<32` chars, or starts with insecure prefixes.
  - Global error handler: `@app.errorhandler(TenantContextError)` returns HTTP `403 FORBIDDEN_NO_RESTAURANT`.
  - Global response hook: `@app.after_request` injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security: max-age=31536000; includeSubDomains`, and `Referrer-Policy: strict-origin-when-cross-origin`.
  - Route decorator: `@require_auth` validates Supabase JWT and populates Flask request-local `g.user`, `g.restaurant_id`, `g.role`.
  - Database error wrapper: `database_error_response(exc, action)` logs the full traceback server-side and returns generic HTTP `503 DATABASE_UNAVAILABLE` (for `httpx.TransportError`, `ConnectionError`, `TimeoutError`) or `500 DATABASE_ERROR` without leaking raw provider exceptions.
- **Data Access Layer:** All persistence flows through the singleton `supabase` Python SDK client (`backend/services/supabase_client.py`) configured with `SUPABASE_SERVICE_ROLE_KEY` (falling back to `SUPABASE_ANON_KEY`). Because the service-role key bypasses Supabase PostgreSQL RLS, **tenant isolation at runtime depends completely on backend route-level `.eq("restaurant_id", restaurant_id)` filtering**.

---

## 11. Backend File-by-File Analysis

| File Path | Lines | Purpose | Classes / Functions | DB / External Calls | Potential Issues |
|---|---|---|---|---|---|
| `api/index.py` | 2 | Vercel serverless WSGI entry point | `app = create_app()` | Indirect via `backend.app` | Calls `create_app()` a second time because `backend/app.py#L73` already ran `app = create_app()` on import. |
| `backend/app.py` | 77 | Flask factory, CORS, security headers, root/UI routes | `create_app`, `handle_tenant_context_error`, `apply_security_headers`, `root`, `dashboard_ui` | None directly | `MAX_CONTENT_LENGTH` not configured (unbounded upload size). Root JSON endpoint list (`L57-63`) omits `/api/v1/auth`, `/api/v1/orders`, `/api/v1/public`. No `Content-Security-Policy` header. |
| `backend/config.py` | 101 | Loads root `.env` and exposes `Config` class | `validate_production_config`, `Config`, `Config.is_configured` | Filesystem (`.env`) | `load_dotenv(..., override=True)` (`L13`) causes local `.env` to override OS env vars. Default production CORS regex `r"https://.*\.vercel\.app"` (`L67`) permits ANY Vercel domain if `CORS_ORIGINS` is unset. `DATABASE_URL` is loaded but unused. |
| `backend/middleware/__init__.py` | 3 | Package export | Exports `require_auth` | None | Clean. |
| `backend/middleware/auth.py` | 103 | Fail-closed JWT authentication & profile tenant resolver | `_unauthorized`, `_forbidden`, `_first_row`, `require_auth` | `supabase.auth.get_user(token)`, `SELECT restaurant_id, role FROM profiles` | Makes 2 remote Supabase round-trips per authenticated API request (no short-lived JWT/profile caching). Sets `g.role`, but no role-checking decorator exists anywhere. |
| `backend/middleware/errors.py` | 28 | Consistent sanitized DB error responses | `is_connectivity_error`, `database_error_response` | Logging only | Imports `httpx` directly without listing `httpx` in `requirements.txt`. |
| `backend/middleware/tenant.py` | 19 | Defense-in-depth tenant context getter | `TenantContextError`, `current_restaurant_id` | Reads `flask.g` | Clean fail-closed helper. |
| `backend/services/__init__.py` | 15 | Package exports | Exports `supabase` + 4 `money_engine` functions | None | Does not re-export `menu_scanner` or `validation`. |
| `backend/services/supabase_client.py` | 71 | Singleton Supabase client + opaque API key adapter | `_build_bootstrap_jwt`, `_apply_api_key`, `init_supabase_client`, `restore_service_role_auth` | Supabase HTTP API | **HIGH Concurrency Bug:** Singleton `supabase` client is mutated when `auth.py` calls `sign_in_with_password()` and restored via `restore_service_role_auth()`. Under multi-threaded Gunicorn (`--threads 4`), concurrent requests can experience corrupted auth headers. Hardcoded dev fallback JWT secret (`L12`) used only for bootstrap instantiation. Directly imports `jwt` without `PyJWT` in `requirements.txt`. |
| `backend/services/validation.py` | 37 | Strict numeric & string validators | `ValidationError`, `parse_finite_number`, `parse_nonempty_string` | None | Rejects `bool`, `NaN`, `Infinity`, out-of-range values. Solid. |
| `backend/services/money_engine.py` | 240 | Pure-Python restaurant financial math | `calculate_prime_cost`, `calculate_menu_matrix`, `calculate_recipe_cost`, `simulate_profit_impact` | None (pure functions) | See Section 17 for detailed formula audit. `calculate_menu_matrix` uses `>=` on both ACM and popularity threshold (so when all items have 0 volume, `popularity_threshold == 0`, placing ALL items in `Stars` or `Plowhorses` and ZERO in `Puzzles`/`Dogs`!). |
| `backend/services/menu_scanner.py` | 363 | Structured OCR text parser + Gemini 2.0 Flash Vision extraction | `_estimate_cost`, `_normalize_extracted_item`, `parse_menu_text`, `_extract_via_gemini_vision`, `scan_menu_payload` | Optional HTTPS `POST` to Google Gemini REST API (`gemini-2.0-flash`) | `GEMINI_API_KEY` passed in query string (`L298`) instead of `x-goog-api-key` header. `DEFAULT_COST_RATIO = 0.32` vs Gemini prompt `30%` vs frontend `34%`. Regex skip list (`L148-156`) is slightly tailored to Pakistani menu flyers (`KATCHERY ROAD`-style `"ROAD,"`, `"TASTE NEVER BEFORE"`, `"PRESS"`). Directly imports `httpx` without declaring it in `requirements.txt`. |
| `backend/routes/__init__.py` | 22 | Blueprint registration | `register_routes` | None | Clean. |
| `backend/routes/health.py` | 15 | Public liveness probe | `health_check` | None | Shallow check (does not verify Supabase connectivity). |
| `backend/routes/auth.py` | 280 | Signup, Login, Current Session | `_bad_request`, `signup`, `login`, `get_current_session` | `supabase.auth.admin.create_user`, `sign_in_with_password`, `admin.delete_user`, `restaurants`, `profiles` | **Security:** Signup auto-confirms emails (`email_confirm: True`, `L49`), no rate limiting or CAPTCHA on signup/login (open tenant spam risk). **Concurrency:** Mutates singleton `supabase` during `sign_in_with_password`. No `/logout` or password reset route. No currency validation allow-list on signup (`L31`). |
| `backend/routes/engine.py` | 196 | Daily financials GET/POST & Menu Matrix GET | `_bad_request`, `get_daily_financials`, `save_daily_financials`, `get_menu_matrix` | `daily_financials`, `menu_items`, `item_sales_logs` | **BUG 1:** `save_daily_financials` uses `.insert(record)` (`L127`) against `UNIQUE(restaurant_id, date)` -> HTTP 500 on same-day re-entry! **BUG 2:** `get_menu_matrix` (`L154-159`) does NOT filter `.eq("is_active", True)`, including archived items in ACM & volume benchmarks. **BUG 3:** `get_daily_financials` hardcodes `target_prime_cost_pct=60.0` (`L57`), ignoring any custom target saved on POST. **Scalability:** `get_menu_matrix` loads ALL `item_sales_logs` rows for the tenant with no date window or SQL aggregation. |
| `backend/routes/menu.py` | 537 | Menu CRUD, Screenshot Scan, Bulk Import, Recipe BOM | `_pack_name_and_description`, `_enrich_menu_item`, `_fetch_owned_item`, `list_menu_items`, `scan_menu`, `bulk_create_menu_items`, `create_menu_item`, `update_menu_item`, `delete_menu_item`, `get_item_recipe`, `_validate_ingredients`, `upsert_item_recipe` | `menu_items`, `recipes`, `menu_scanner` | **CRITICAL BUG:** Line 327 calls undefined `_unpack_name_and_description(...)` -> `NameError` (HTTP 500) if a PUT payload contains `description` without `name`! **Data Design:** Packs `description` into `menu_items.name` (`"Name :: Desc"[:255]`), silently truncating long descriptions and breaking alphabetical DB sorting if separator appears in name. **DoS Risk:** No image upload byte limit in `scan_menu` (`L126`, `L147`). |
| `backend/routes/orders.py` | 658 | Public QR menu, order placement, order tracking, LED feed, owner orders, status updates, payment settings | `public_menu`, `place_order`, `track_order`, `public_led_board`, `list_orders`, `update_order_status`, `get_payment_settings`, `update_payment_settings` + rate limiter & payment/notes packer | `restaurants`, `menu_items`, `orders`, `order_items` | **Architecture:** Packs `payment_method` & `payment_ref` into `orders.notes` (`[Pay:method|Ref:ref] notes`[:500]), truncating notes if long. **Security:** In-memory rate limiter ineffective across Vercel serverless instances and trusts spoofable `X-Forwarded-For` (`L66`). **Data Silo:** Marking an order `completed` never writes to `item_sales_logs` or `daily_financials`. No order state-machine enforcement (e.g., cancelled order can be moved back to pending/completed). |
| `backend/routes/simulation.py` | 98 | What-if profit simulation API | `_bad_request`, `_pct`, `run_profit_simulation` | `daily_financials` (limit 30) | Sums `limit(30)` rows without checking if fewer than 30 days exist or whether rows span >30 calendar days. No date range parameter. |

---

## 12. API Documentation

Every HTTP endpoint verified in `backend/app.py` and `backend/routes/*.py` is documented below. Total: **23 routes** (3 root/UI routes + 1 health route + 19 `/api/v1/*` routes).

### 12.1 Complete API Reference Table

| # | Method | Route | Auth / AuthZ | Request Params / Payload | Success Response | Error Codes | DB Tables Touched | Frontend Caller |
|---|---|---|---|---|---|---|---|---|
| 1 | `GET` | `/` | Public | Header `Accept` (`text/html` vs JSON) | `200` HTML (`index.html`) or API metadata JSON | — | None | Browser entry |
| 2 | `GET` | `/dashboard`, `/app` | Public | None | `200` `frontend/index.html` | — | None | Browser entry |
| 3 | `GET` | `/health` | Public | None | `200` `{ status: "healthy", service, version, environment }` | — | None | `app.js` (30s poll + click) |
| 4 | `POST` | `/api/v1/auth/signup` | Public | JSON `{ email, password (>=6), restaurant_name, currency? }` | `201` `{ success, access_token, user, restaurant }` | `400`, `409 EMAIL_EXISTS`, `500/503` | `auth.users`, `restaurants`, `profiles` | `app.js` (`#auth-form` signup) |
| 5 | `POST` | `/api/v1/auth/login` | Public | JSON `{ email \| username, password }` | `200` `{ success, access_token, user, restaurant }` | `400`, `401 INVALID_CREDENTIALS`, `403 PROFILE_NOT_FOUND / RESTAURANT_NOT_ASSIGNED`, `500/503` | `auth.users`, `profiles`, `restaurants` | `app.js`, `led.js` |
| 6 | `GET` | `/api/v1/auth/me` | `@require_auth` (Any role) | Header `Authorization: Bearer <JWT>` | `200` `{ success, user: {id, email, role}, restaurant: {id, name, currency} }` | `401`, `403`, `500/503` | `profiles`, `restaurants` | `app.js` (`initializeSession`) |
| 7 | `GET` | `/api/v1/daily-financials` | `@require_auth` (Tenant) | None | `200` `{ success, restaurant_id, has_data, data: <prime_cost_obj>, history: [<=7 rows] }` | `401`, `403`, `500/503` | `daily_financials` | `dashboard.js` (`loadFinancials`) |
| 8 | `POST` | `/api/v1/daily-financials` | `@require_auth` (Tenant) | JSON `{ gross_sales (>0), cogs (>=0), labor_cost (>=0), date? (ISO), target_prime_cost_pct? (0..100) }` | `201` `{ success, metrics, saved_record }` | `400`, `401`, `403`, `500/503` | `daily_financials` (INSERT) | `dashboard.js` (`handleLogFinancials`) |
| 9 | `GET` | `/api/v1/menu-matrix` | `@require_auth` (Tenant) | None | `200` `{ success, restaurant_id, data: { items, quadrants, benchmarks, summary } }` | `401`, `403`, `500/503` | `menu_items`, `item_sales_logs` | `matrix.js` (`loadMatrix`) |
| 10 | `GET` | `/api/v1/menu/` | `@require_auth` (Tenant) | None | `200` `{ success, restaurant_id, count, data: [enriched items] }` | `401`, `403`, `500/503` | `menu_items` | `menu.js` (`loadMenu`) |
| 11 | `POST` | `/api/v1/menu/` | `@require_auth` (Tenant) | JSON `{ name, selling_price\|price, cost_price\|cost?, category?, description?, is_active? }` | `201` `{ success, data: <enriched item> }` | `400`, `401`, `403`, `500/503` | `menu_items` (INSERT) | `menu.js` (`handleCreateItem`) |
| 12 | `PUT` | `/api/v1/menu/<item_id>` | `@require_auth` (Tenant) | JSON subset of `{ name, description, category, is_active, selling_price\|price, cost_price\|cost }` | `200` `{ success, data: <enriched item> }` | `400`, `401`, `403`, `404`, `500/503` | `menu_items` (SELECT/UPDATE) | `menu.js` (`handleUpdateItem`) |
| 13 | `DELETE` | `/api/v1/menu/<item_id>` | `@require_auth` (Tenant) | Query `?permanent=true\|1\|yes` (optional; default soft-delete) | `200` `{ success, message, item_id }` | `401`, `403`, `404`, `500/503` | `menu_items` (UPDATE or DELETE) | `menu.js` (`deleteItem`, uses `?permanent=true`) |
| 14 | `POST` | `/api/v1/menu/scan` | `@require_auth` (Tenant) | Multipart (`image\|file`, `ocr_text?`, `expand_sizes?`) OR JSON (`image_base64?`, `mime_type?`, `ocr_text?`, `items?`, `expand_sizes?`) | `200` `{ success, restaurant_id, source, count, items }` | `400`, `401`, `403` | None (Optional external Gemini Vision HTTPS call) | `menu.js` (`runMenuScan`) |
| 15 | `POST` | `/api/v1/menu/bulk` | `@require_auth` (Tenant) | JSON `{ items: [1..500 menu item objects] }` | `201` `{ success, restaurant_id, inserted_count, data }` | `400`, `401`, `403`, `500/503` | `menu_items` (Batch INSERT) | `menu.js` (`saveScannedMenu`) |
| 16 | `GET` | `/api/v1/menu/<item_id>/recipe` | `@require_auth` (Tenant + ownership) | Path `item_id` | `200` `{ success, menu_item_id, menu_item, ingredients, calculated_recipe_cost }` | `401`, `403`, `404`, `500/503` | `menu_items` (check), `recipes` (SELECT) | `menu.js` (`openRecipeModal`) |
| 17 | `POST` | `/api/v1/menu/<item_id>/recipe` | `@require_auth` (Tenant + ownership) | JSON `{ ingredients: [<=200 { ingredient_name, quantity>=0.001, unit, unit_cost>=0 }] }` | `201` `{ success, menu_item_id, calculated_cost_price, ingredients_count, ingredients, updated_menu_item }` | `400`, `401`, `403`, `404`, `500/503` | `menu_items` (check & UPDATE), `recipes` (SELECT, INSERT, DELETE) | `menu.js` (`saveRecipe`) |
| 18 | `POST` | `/api/v1/simulation/run` | `@require_auth` (Tenant) | JSON `{ ingredient_inflation_pct\|inflation_pct, price_change_pct\|menu_markup_pct, labor_change_pct\|labor_adjustment_pct, baseline_financials? }` (`-100..1000`) | `200` `{ success, restaurant_id, simulation: { parameters, baseline, projected, impact } }` | `400`, `401`, `403`, `422 NO_BASELINE_DATA`, `500/503` | `daily_financials` (SELECT limit 30 if no explicit baseline) | `simulation.js` (`runSimulation`) |
| 19 | `GET` | `/api/v1/public/restaurants/<restaurant_id>/menu` | Public (UUID validated) | Path `restaurant_id` (UUID) | `200` `{ success, restaurant: {id, name, currency, payment_details}, count, items: [{id, name, description, category, price}] }` | `404`, `500/503` | `restaurants`, `menu_items` (`is_active=True`, price > 0, no cost fields) | `customer-order.js` (`loadMenu`) |
| 20 | `POST` | `/api/v1/public/restaurants/<restaurant_id>/orders` | Public (Rate-limited: 15/10min per IP) | JSON `{ customer_name*, table_number?, customer_phone?, payment_method?, payment_ref?, notes?, items*: [1..50 {menu_item_id, quantity 1..50}] }` (must provide table or phone) | `201` `{ success, order: {id, code, status, total, currency, restaurant_name, table_number, payment_method, payment_ref, created_at, updated_at, items} }` | `400`, `404`, `409 ITEMS_UNAVAILABLE`, `429 RATE_LIMITED`, `500/503` | `restaurants`, `menu_items` (price lookup), `orders` (INSERT + rollback), `order_items` (INSERT) | `customer-order.js` (`placeOrder`) |
| 21 | `GET` | `/api/v1/public/orders/<order_id>` | Public (Capability UUID) | Path `order_id` (UUID) | `200` `{ success, order: {id, code, status, total, currency, restaurant_name, table_number, payment_method, payment_ref, created_at, updated_at, items} }` (no customer_name/phone) | `404`, `500/503` | `orders`, `restaurants`, `order_items` | `customer-order.js` (2.5s poll + refresh) |
| 22 | `GET` | `/api/v1/public/restaurants/<restaurant_id>/led` | Public (UUID validated) | Path `restaurant_id` (UUID) | `200` `{ success, restaurant: {id, name}, count, orders: [<=100 active orders without phone/totals] }` | `404`, `500/503` | `restaurants`, `orders` (`status IN (pending, accepted, preparing, ready)`), `order_items` | `led.js` (3s poll) |
| 23 | `GET` | `/api/v1/orders` & `/api/v1/orders/` | `@require_auth` (Tenant) | Query `?status=<valid>&limit=<1..200>` (default 50) | `200` `{ success, restaurant_id, count, data: [orders with unpacked payment/notes + items] }` | `400`, `401`, `403`, `500/503` | `orders`, `order_items` | `orders.js` (5s poll, `limit=100`) |
| 24 | `PUT` | `/api/v1/orders/<order_id>/status` | `@require_auth` (Tenant) | JSON `{ status: pending\|accepted\|preparing\|ready\|completed\|cancelled }` | `200` `{ success, data: <updated order + code> }` | `400`, `401`, `403`, `404`, `500/503` | `orders` (UPDATE scoped by `restaurant_id`) | `orders.js`, `led.js` |
| 25 | `GET` | `/api/v1/orders/payment-settings` | `@require_auth` (Tenant) | None | `200` `{ success, data: <sanitized payment_details dict> }` | `401`, `403`, `404`, `500/503` | `restaurants` (SELECT) | `orders.js` (`loadPaymentSettings`) |
| 26 | `PUT` | `/api/v1/orders/payment-settings` | `@require_auth` (Tenant) | JSON subset of 8 payment detail strings (`bank_name`, `account_title`, `account_number`, `iban`, `wallet_provider`, `wallet_number`, `wallet_title`, `instructions`) | `200` `{ success, data: <saved payment_details dict> }` | `400`, `401`, `403`, `404`, `503 MIGRATION_REQUIRED`, `500/503` | `restaurants` (UPDATE `payment_details`) | `orders.js` (`savePaymentSettings`) |

*(Note: Routes 1–26 count `/dashboard` and `/app` as one pair and `/api/v1/orders` + `/api/v1/orders/` as one pair.)*

---

## 13. Database Documentation

### 13.1 Technology & Schema Management
- **Engine:** Supabase PostgreSQL 14+ with extensions `uuid-ossp` and `pgcrypto`.
- **Schema Files:**
  - `database/migrations/001_core_schema.sql`: Core 5 tables + price sync trigger.
  - `database/migrations/002_recipes.sql`: `recipes` table + timestamp trigger.
  - `database/migrations/003_row_level_security.sql`: `public.current_restaurant_id()` + RLS policies for the 6 core tables.
  - `database/migrations/004_customer_orders.sql`: `orders` and `order_items` tables + timestamp trigger + RLS policies.
  - `database/migrations/005_payment_details.sql`: `ALTER TABLE public.restaurants ADD COLUMN IF NOT EXISTS payment_details JSONB NOT NULL DEFAULT '{}'::jsonb;`.
  - `database/schema.sql`: Consolidated idempotent script containing migrations `001` through `004`, **but missing migration `005`** (`payment_details`).
- **Migration Execution:** No automated migration runner (no Alembic/Flyway/Supabase CLI migrations folder); SQL scripts are applied manually via the Supabase SQL Editor.

### 13.2 Complete Table Inventory (8 Tables in `public` Schema)

| Table | Primary Key | Columns & Data Types | Foreign Keys & Cascade | Constraints & Triggers | Indexes | RLS Enabled? |
|---|---|---|---|---|---|---|
| `restaurants` | `id UUID` (`uuid_generate_v4()`) | `name VARCHAR(255) NOT NULL`, `currency VARCHAR(10) DEFAULT 'USD'`, `payment_details JSONB DEFAULT '{}'` *(mig 005)*, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | None (root tenant) | No `updated_at` trigger | `idx_restaurants_name(name)` | Yes (`SELECT`, `UPDATE` for owner/admin) |
| `profiles` | `id UUID` | `restaurant_id UUID`, `role VARCHAR(50) DEFAULT 'member'`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | `id -> auth.users(id) CASCADE`; `restaurant_id -> restaurants(id) CASCADE` | `CHECK (role IN ('owner','admin','manager','member'))`; no `updated_at` trigger | `idx_profiles_restaurant_id(restaurant_id)` | Yes (`SELECT`, `INSERT`, `UPDATE` — **vulnerable**, see Sec 23) |
| `menu_items` | `id UUID` (`uuid_generate_v4()`) | `restaurant_id UUID NOT NULL`, `name VARCHAR(255) NOT NULL`, `category VARCHAR(100) DEFAULT 'General'`, `selling_price NUMERIC(10,2) NOT NULL`, `price NUMERIC(10,2) NOT NULL`, `cost_price NUMERIC(10,2) DEFAULT 0.0`, `cost NUMERIC(10,2) DEFAULT 0.0`, `is_active BOOLEAN DEFAULT true`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | `restaurant_id -> restaurants(id) CASCADE` | `CHECK (>=0)` on all 4 price/cost columns; `trg_sync_menu_item_prices` (`BEFORE INSERT OR UPDATE`) syncs `selling_price<->price`, `cost_price<->cost`, and sets `updated_at` | `idx_menu_items_restaurant_id`, `idx_menu_items_restaurant_active(restaurant_id, is_active)`, `idx_menu_items_category(restaurant_id, category)` | Yes (`SELECT/INSERT/UPDATE/DELETE` by `current_restaurant_id()`) |
| `daily_financials` | `id UUID` (`uuid_generate_v4()`) | `restaurant_id UUID NOT NULL`, `date DATE NOT NULL`, `gross_sales NUMERIC(12,2)`, `cogs NUMERIC(12,2)`, `labor_cost NUMERIC(12,2)`, `prime_cost NUMERIC(12,2)`, `prime_cost_pct NUMERIC(6,2) NULL`, `status VARCHAR(20)`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | `restaurant_id -> restaurants(id) CASCADE` | `CHECK (>=0)` on numeric cols; `CHECK (status IN ('HEALTHY','ALERT','NO_DATA'))`; `UNIQUE(restaurant_id, date)`; no `updated_at` trigger | `idx_daily_financials_restaurant_date(restaurant_id, date DESC)` | Yes (`SELECT/INSERT/UPDATE/DELETE` by `current_restaurant_id()`) |
| `item_sales_logs` | `id UUID` (`uuid_generate_v4()`) | `restaurant_id UUID NOT NULL`, `item_id UUID NOT NULL`, `quantity INTEGER NOT NULL`, `sale_date DATE DEFAULT CURRENT_DATE`, `created_at TIMESTAMPTZ` | `restaurant_id -> restaurants(id) CASCADE`; `item_id -> menu_items(id) CASCADE` | `CHECK (quantity >= 0)` | `idx_item_sales_logs_restaurant_item(restaurant_id, item_id)`, `idx_item_sales_logs_restaurant_date(restaurant_id, sale_date DESC)` | Yes (`SELECT/INSERT/UPDATE/DELETE` by `current_restaurant_id()`) |
| `recipes` | `id UUID` (`uuid_generate_v4()`) | `menu_item_id UUID NOT NULL`, `ingredient_name VARCHAR(255) NOT NULL`, `quantity NUMERIC(10,3) NOT NULL`, `unit VARCHAR(50) NOT NULL`, `unit_cost NUMERIC(10,2) NOT NULL`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | `menu_item_id -> menu_items(id) CASCADE` | `CHECK (quantity > 0)`, `CHECK (unit_cost >= 0)`; `trg_update_recipe_timestamp` (`BEFORE UPDATE`) | `idx_recipes_menu_item_id(menu_item_id)` | Yes (`EXISTS` join via `menu_items.restaurant_id`) |
| `orders` | `id UUID` (`uuid_generate_v4()`) | `restaurant_id UUID NOT NULL`, `table_number VARCHAR(30)`, `customer_name VARCHAR(100) NOT NULL`, `customer_phone VARCHAR(30)`, `notes VARCHAR(500)`, `status VARCHAR(20) DEFAULT 'pending'`, `subtotal NUMERIC(12,2)`, `total NUMERIC(12,2)`, `created_at TIMESTAMPTZ`, `updated_at TIMESTAMPTZ` | `restaurant_id -> restaurants(id) CASCADE` | `CHECK (status IN ('pending','accepted','preparing','ready','completed','cancelled'))`; `CHECK (subtotal >= 0)`, `CHECK (total >= 0)`; `trg_update_order_timestamp` (`BEFORE UPDATE`) | `idx_orders_restaurant_created(restaurant_id, created_at DESC)`, `idx_orders_restaurant_status(restaurant_id, status)` | Yes (`SELECT/UPDATE/DELETE` for tenant; intentionally NO `INSERT` policy) |
| `order_items` | `id UUID` (`uuid_generate_v4()`) | `order_id UUID NOT NULL`, `restaurant_id UUID NOT NULL`, `menu_item_id UUID NULL`, `item_name VARCHAR(255) NOT NULL`, `unit_price NUMERIC(10,2)`, `quantity INTEGER`, `line_total NUMERIC(12,2)`, `created_at TIMESTAMPTZ` | `order_id -> orders(id) CASCADE`; `restaurant_id -> restaurants(id) CASCADE`; `menu_item_id -> menu_items(id) SET NULL` | `CHECK (unit_price >= 0)`, `CHECK (quantity BETWEEN 1 AND 99)`, `CHECK (line_total >= 0)` | `idx_order_items_order_id(order_id)`, `idx_order_items_restaurant_id(restaurant_id)` | Yes (`SELECT/DELETE` for tenant; intentionally NO `INSERT` policy) |

### 13.3 Entity-Relationship Diagram

```mermaid
erDiagram
    AUTH_USERS ||--|| PROFILES : "1:1 (id PK/FK CASCADE)"
    RESTAURANTS ||--o{ PROFILES : "has members (CASCADE)"
    RESTAURANTS ||--o{ MENU_ITEMS : "owns catalog (CASCADE)"
    RESTAURANTS ||--o{ DAILY_FINANCIALS : "logs daily KPIs (CASCADE)"
    RESTAURANTS ||--o{ ITEM_SALES_LOGS : "records sales (CASCADE)"
    RESTAURANTS ||--o{ ORDERS : "receives QR orders (CASCADE)"
    RESTAURANTS ||--o{ ORDER_ITEMS : "scopes line items (CASCADE)"
    MENU_ITEMS ||--o{ RECIPES : "composed of BOM (CASCADE)"
    MENU_ITEMS ||--o{ ITEM_SALES_LOGS : "tracked in volume (CASCADE)"
    MENU_ITEMS ||--o{ ORDER_ITEMS : "ordered as (SET NULL)"
    ORDERS ||--o{ ORDER_ITEMS : "contains lines (CASCADE)"

    RESTAURANTS {
        uuid id PK
        varchar name
        varchar currency
        jsonb payment_details
        timestamptz created_at
        timestamptz updated_at
    }
    PROFILES {
        uuid id PK_FK
        uuid restaurant_id FK
        varchar role
        timestamptz created_at
        timestamptz updated_at
    }
    MENU_ITEMS {
        uuid id PK
        uuid restaurant_id FK
        varchar name
        varchar category
        numeric selling_price
        numeric price
        numeric cost_price
        numeric cost
        boolean is_active
    }
    RECIPES {
        uuid id PK
        uuid menu_item_id FK
        varchar ingredient_name
        numeric quantity
        varchar unit
        numeric unit_cost
    }
    DAILY_FINANCIALS {
        uuid id PK
        uuid restaurant_id FK
        date date UK
        numeric gross_sales
        numeric cogs
        numeric labor_cost
        numeric prime_cost
        numeric prime_cost_pct
        varchar status
    }
    ITEM_SALES_LOGS {
        uuid id PK
        uuid restaurant_id FK
        uuid item_id FK
        integer quantity
        date sale_date
    }
    ORDERS {
        uuid id PK
        uuid restaurant_id FK
        varchar table_number
        varchar customer_name
        varchar customer_phone
        varchar notes
        varchar status
        numeric subtotal
        numeric total
    }
    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        uuid restaurant_id FK
        uuid menu_item_id FK
        varchar item_name
        numeric unit_price
        integer quantity
        numeric line_total
    }
```

### 13.4 Seed Data (`database/seed_demo_data.py`)
- Seeds a fixed UUID restaurant `00000000-0000-0000-0000-000000000001` (`"L'Osteria Downtown (Primary)"`, `USD`), 8 menu items spanning all 4 Kasavana-Smith quadrants, 7 recipe ingredients (for 2 dishes), 8 `item_sales_logs` entries, and 7 trailing days of `daily_financials`.
- Supports `--clean` flag to purge the demo restaurant and child records.
- **Note:** `DEMO_RECIPES` and `DEMO_SALES_LOGS` omit primary keys (`id`), so re-running `seed_demo_data.py` without `--clean` inserts duplicate rows into `recipes` and `item_sales_logs`. Also, it creates no `auth.users` or `profiles` rows, so a user cannot log into the seeded restaurant unless manually linked in Supabase.

---

## 14. Authentication & Authorization

### 14.1 Authentication Mechanics
- **Identity Provider:** Supabase GoTrue Auth (`supabase.auth`). Password hashing (bcrypt/scrypt) and JWT signing are delegated entirely to Supabase Auth.
- **Signup (`POST /api/v1/auth/signup`):**
  1. Validates email contains `@`, password length >= 6, and non-empty `restaurant_name`.
  2. Calls `supabase.auth.admin.create_user({"email", "password", "email_confirm": True})` — **bypasses email verification**.
  3. Inserts a new `restaurants` row (`name`, `currency` defaulting to `USD`, though `app.js` sends `"PKR"`).
  4. Inserts a `profiles` row linking `id = user_id`, `restaurant_id`, `role = "owner"`.
  5. Calls `supabase.auth.sign_in_with_password` to mint a session JWT, restoring the service-role key in `finally:`.
  6. On any exception after step 1, executes best-effort rollback (`DELETE` restaurant, `admin.delete_user`).
- **Login (`POST /api/v1/auth/login`):**
  - Accepts `email` or `username`. If no `@` is present, appends `@kitchen.restaurant.local` (`backend/routes/auth.py#L156`).
  - Authenticates via `supabase.auth.sign_in_with_password`, looks up `profiles` (fails closed with `403` if missing or unassigned), fetches `restaurants` row, and returns `{ access_token, user, restaurant }`.
- **Session Verification (`GET /api/v1/auth/me` & `@require_auth`):**
  - Extracts `Authorization: Bearer <token>`, calls `supabase.auth.get_user(token)`, queries `profiles` for `(restaurant_id, role)`, and binds `g.user`, `g.restaurant_id`, `g.role`.
- **Logout:** Client-side only (`api.clearSession()` removes `localStorage` keys and sets `sessionStorage["rme_explicit_signout"] = "1"`). **No server-side token revocation / `/api/v1/auth/logout` exists.**
- **Password Reset / OAuth / MFA / Token Refresh:** **Not Implemented.** When a Supabase access JWT expires (typically 1 hour), the next API call returns `401`, triggering `rme:unauthorized`, clearing the session, and either re-opening the auth modal or auto-reconnecting to the hardcoded workspace in `app.js`/`led.js`!

### 14.2 Authorization (RBAC)
- **Database Schema:** `profiles.role` allows `('owner', 'admin', 'manager', 'member')`. RLS policy `tenant_update_restaurants` restricts `restaurants` `UPDATE` to `('owner', 'admin')`.
- **Backend API Enforcement:** **NONE.** `backend/middleware/auth.py#L99` stores `g.role`, but **zero routes check `g.role`**. Because the backend uses the Supabase service-role key (bypassing RLS), a `member` user has identical privileges to an `owner` across all endpoints (including deleting menu items, viewing financials, and overwriting bank/wallet payment settings).

---

## 15. Multi-Tenant Architecture

### 15.1 Isolation Model
- **Shared Database, Shared Schema, Row-Level Discriminator (`restaurant_id UUID`).**
- **One User = One Restaurant:** `profiles.id` is `PRIMARY KEY REFERENCES auth.users(id)` with a single `restaurant_id` column. There is **no join table** (`restaurant_memberships`), so a single user account cannot belong to or switch between multiple restaurants/branches.
- **Application-Layer Enforcement:**
  - Every authenticated route calls `restaurant_id = current_restaurant_id()` (`backend/middleware/tenant.py`), which raises `TenantContextError` (HTTP `403`) if `g.restaurant_id` is absent.
  - Every query against `menu_items`, `daily_financials`, `item_sales_logs`, `orders`, and `order_items` explicitly filters `.eq("restaurant_id", restaurant_id)` or stamps `"restaurant_id": restaurant_id` on insert (never trusting client payload `restaurant_id`).
  - Recipe operations (`/api/v1/menu/<item_id>/recipe`) verify ownership via `_fetch_owned_item(item_id, restaurant_id)` before querying or modifying `recipes`.
  - Cross-tenant resource lookups return identical `404 NOT_FOUND` responses to prevent object-existence enumeration.
- **Database-Layer Enforcement (RLS):**
  - Enabled on all 8 tables (`003_row_level_security.sql` + `004_customer_orders.sql`) using `public.current_restaurant_id()`.
  - **Crucial Caveat:** Because the Flask backend initializes `supabase` with `SUPABASE_SERVICE_ROLE_KEY`, PostgreSQL RLS is **bypassed** during all Flask API requests. RLS only protects against direct client-to-Supabase access (and contains a critical self-update vulnerability on `profiles` — see Section 23).
- **Single-Tenant Hardcoding Regression:** Despite the multi-tenant backend, recent UI commits introduced single-tenant Pizza Club Sargodha hardcoding across the frontend:
  - Hardcoded auto-login credentials (`app.js#L28-29`, `led.js#L24-25`, `led.html#L72,L77`).
  - Hardcoded Pizza Club Sargodha tenant UUID in `index.html#L891` (`led.html?r=f09f02fd-f467-4b8a-802b-b39efee0a831`).
  - Hardcoded `"Pizza Club Sargodha"`, `"Taste Never Before..."`, and `"Pakistani Rupee (PKR)"` text in `index.html`, `order.html`, and `led.html`.

---

## 16. Restaurant Business Features

| Business Domain | Status | Frontend Implementation | Backend / API Implementation | Database Tables | Key Gaps / Issues |
|---|---|---|---|---|---|
| **Restaurant Profile & Onboarding** | Partially Implemented | Signup modal (`index.html`, `app.js`); active restaurant pill | `POST /api/v1/auth/signup`, `GET /api/v1/auth/me` | `restaurants`, `profiles` | No UI/API to edit restaurant name, currency, address, logo, or tax rate after signup; no multi-branch switching. |
| **Daily Financial Ledger & Prime Cost** | Implemented (with bug) | Tab 1 (`dashboard.js`): 4 KPIs, Prime Cost gauge, 7-day SVG chart, entry form | `GET/POST /api/v1/daily-financials` (`engine.py`, `money_engine.py`) | `daily_financials` | Re-entering same date triggers HTTP 500 (`UNIQUE` violation); no edit/delete of historical days; no date-range selector beyond 7 days. |
| **Menu Catalog CRUD** | Implemented (with bug) | Tab 3 (`menu.js`): searchable/filterable table, Add/Edit modals, Delete | `GET/POST/PUT/DELETE /api/v1/menu/*` (`menu.py`) | `menu_items` | `PUT` with only `description` crashes (`NameError`); frontend calls `?permanent=true` delete instead of soft-archive; descriptions packed into 255-char `name` column. |
| **Menu Screenshot / OCR Digitizer** | Implemented | Tab 3 (`menu.js`): file upload preview, optional Tesseract.js v5 fallback, editable review table, batch save | `POST /api/v1/menu/scan`, `POST /api/v1/menu/bulk` (`menu.py`, `menu_scanner.py`) | `menu_items` | No duplicate detection on bulk save; no file-size limit; Gemini Vision requires unconfigured/unverified `GEMINI_API_KEY`. |
| **Menu Engineering (Kasavana-Smith Matrix)** | Partially Broken (UI mismatch) | Tab 2 (`matrix.js`): benchmark chips, category & quadrant filters, sorted dish cards with Edit/Simulator actions | `GET /api/v1/menu-matrix` (`engine.py`, `money_engine.py`) | `menu_items`, `item_sales_logs` | Puzzles quadrant removed from DOM (`index.html`) while counted in totals -> Puzzle dishes invisible; no UI/API to log `item_sales_logs` (volume stays `0` unless seeded manually!); archived items included in calculation. |
| **Recipe & Plate Costing (BOM)** | Implemented (with minor UI bug) | Tab 3 (`menu.js`): Recipe modal with dynamic rows, live plate cost & margin preview | `GET/POST /api/v1/menu/<id>/recipe` (`menu.py`, `money_engine.py`) | `recipes`, `menu_items` | No shared ingredient master catalog (unit cost changes must be edited dish-by-dish); deleting a row in modal resets unsaved edits in other rows. |
| **What-If Profit Simulation** | Implemented (with baseline mismatch) | Tab 4 (`simulation.js`): 3 sliders (`-10%..+30%`), hero delta, baseline vs projected table | `POST /api/v1/simulation/run` (`simulation.py`, `money_engine.py`) | `daily_financials` | Local preview uses 1 day while server sums up to 30 days; does not model price elasticity, fixed overhead, or per-category/item price changes. |
| **QR Table Menu & Guest Ordering** | Implemented | `order.html`, `customer-order.js`, Tab 5 QR single/bulk generator (`orders.js`) | `GET /api/v1/public/restaurants/<id>/menu`, `POST .../orders`, `GET /api/v1/public/orders/<id>` (`orders.py`) | `restaurants`, `menu_items`, `orders`, `order_items` | No item modifiers/size selector (pizzas with 4 sizes only charge `Small` base price unless sizes were expanded!); no tax/delivery fee calculation; closing tracking modal pauses active-order-bar polling. |
| **Manual Bank & Mobile Wallet Payments** | Implemented (with polling bug) | Tab 5 payment form (`orders.js`), guest checkout copyable details + Txn Ref (`customer-order.js`) | `GET/PUT /api/v1/orders/payment-settings` (`orders.py`) | `restaurants.payment_details` (mig 005), `orders.notes` | Polling overwrites unsaved form inputs every 5s (`orders.js#L65,L146`); payment metadata packed into `orders.notes` string; no automated payment verification. |
| **Kitchen / Hall Live LED Display (KDS)** | Implemented (with security flaw) | `led.html`, `led.js`: 3-column Kanban board, audio chimes, Kitchen/Hall toggle, optimistic actions | `GET /api/v1/public/restaurants/<id>/led`, `PUT /api/v1/orders/<id>/status` (`orders.py`) | `orders`, `order_items` | Hardcoded owner auto-login lets any public viewer mutate order statuses; completed orders don't update `item_sales_logs` or `daily_financials`. |
| **Inventory / Stock / Waste / Suppliers / Purchasing / Staff / CRM / Loyalty / Marketing / Reviews** | **Not Found** | None | None | None | Completely absent from codebase. |

---

## 17. Money Engine Logic & Formulas

All core financial calculations reside in `backend/services/money_engine.py` (with parallel display math in `frontend/js/dashboard.js`, `matrix.js`, `menu.js`, and `simulation.js`).

### 17.1 Prime Cost & Operational Health
- **Source:** `backend/services/money_engine.py#L4-L40` (`calculate_prime_cost`)
- **Called by:** `GET/POST /api/v1/daily-financials` (`backend/routes/engine.py`)
- **Database Source:** `daily_financials` (`gross_sales`, `cogs`, `labor_cost`)
- **Exact Formulas:**
  $$\text{Prime Cost} = \text{round}(\text{COGS} + \text{Labor Cost},\ 2)$$
  $$\text{Prime Cost \%} = \begin{cases} \text{round}\left(\dfrac{\text{Prime Cost}}{\text{Gross Sales}} \times 100,\ 2\right) & \text{if } \text{Gross Sales} > 0 \text{ and finite} \\ \text{None} & \text{otherwise} \end{cases}$$
  $$\text{Status} = \begin{cases} \text{"HEALTHY"} & \text{if } \text{Gross Sales} > 0 \text{ and } \text{Prime Cost \%} \le \text{Target \%}\ (\text{default } 60.0) \\ \text{"ALERT"} & \text{if } (\text{Gross Sales} > 0 \text{ and } \text{Prime Cost \%} > \text{Target \%}) \text{ or } (\text{Gross Sales} \le 0 \text{ and } \text{Prime Cost} > 0) \\ \text{"NO\_DATA"} & \text{if } \text{Gross Sales} \le 0 \text{ and } \text{Prime Cost} \le 0 \end{cases}$$
- **Assumptions & Limitations:**
  - `GET /api/v1/daily-financials` (`engine.py#L57`) always passes `target_prime_cost_pct=60.0` (cannot store per-restaurant target in DB).
  - Does not track fixed operating expenses (rent, utilities, marketing, delivery commissions), tax, or true Net Profit — the "15%–22% Net Profit Margin" card in `index.html#L238` is static educational copy, not computed from tenant data.

### 17.2 Kasavana-Smith Menu Engineering Matrix
- **Source:** `backend/services/money_engine.py#L42-L152` (`calculate_menu_matrix`)
- **Called by:** `GET /api/v1/menu-matrix` (`backend/routes/engine.py#L143-L196`)
- **Database Sources:** `menu_items` (`id, name, category, price, cost`) + `item_sales_logs` (`item_id, quantity`)
- **Exact Formulas (for $N$ items):**
  For each item $i$:
  $$\text{CM}_i = \text{round}(\text{price}_i - \text{cost}_i,\ 2)$$
  $$\text{Food Cost \%}_i = \begin{cases} \text{round}\left(\dfrac{\text{cost}_i}{\text{price}_i} \times 100,\ 1\right) & \text{if } \text{price}_i > 0 \\ 0.0 & \text{otherwise} \end{cases}$$
  $$\text{Total Profit}_i = \text{round}(\text{CM}_i \times \text{volume}_i,\ 2)$$
  Aggregate benchmarks:
  $$\text{Total Volume} = \sum_{i=1}^{N} \text{volume}_i, \qquad \text{Total Gross Profit} = \sum_{i=1}^{N} \text{Total Profit}_i$$
  $$\text{ACM} = \begin{cases} \dfrac{\text{Total Gross Profit}}{\text{Total Volume}} & \text{if } \text{Total Volume} > 0 \\ \dfrac{1}{N} \sum_{i=1}^{N} \text{CM}_i & \text{if } \text{Total Volume} = 0 \end{cases}$$
  $$\text{Average Volume} = \dfrac{\text{Total Volume}}{N}, \qquad \text{Popularity Threshold} = 0.70 \times \text{Average Volume}$$
  Quadrant Classification (using inclusive `>=` comparisons, `money_engine.py#L109-L128`):
  - **Stars:** $\text{CM}_i \ge \text{ACM}$ AND $\text{volume}_i \ge \text{Popularity Threshold}$
  - **Plowhorses:** $\text{CM}_i < \text{ACM}$ AND $\text{volume}_i \ge \text{Popularity Threshold}$
  - **Puzzles:** $\text{CM}_i \ge \text{ACM}$ AND $\text{volume}_i < \text{Popularity Threshold}$
  - **Dogs:** $\text{CM}_i < \text{ACM}$ AND $\text{volume}_i < \text{Popularity Threshold}$
- **Potential Errors & Edge Cases Verified in Code:**
  1. **Zero-Volume Collapse:** When no `item_sales_logs` exist (which is the default state for any new restaurant since QR orders don't log sales), `Total Volume = 0`, `Popularity Threshold = 0.0`, and every item satisfies `volume (0) >= 0.0` (`is_high_volume = True`). Consequently, **every zero-sales item is misclassified as High Popularity (`Stars` or `Plowhorses`)**, never `Puzzles` or `Dogs`!
  2. **Category Mixing Bias:** Kasavana-Smith engineering normally evaluates items within comparable menu categories (e.g., Mains vs Mains). Here, backend computes ACM and Popularity Threshold globally across ALL categories combined (e.g., comparing Rs. 3,350 Deals against Rs. 190 Paratha Rolls), and the frontend category dropdown only filters the pre-classified cards without recalculating category ACM.
  3. **Archived Items Contamination:** `backend/routes/engine.py#L154-L159` omits `.eq("is_active", True)`, so inactive/archived items distort `N`, `ACM`, and `Popularity Threshold`.
  4. **All-Time Cumulative Volume:** `item_sales_logs` has no date-range filter (`sale_date` is never filtered in `engine.py#L160-L165`), so older discontinued items retain historical volume forever.

### 17.3 Recipe Bill-of-Materials (BOM) Portion Costing
- **Source:** `backend/services/money_engine.py#L154-L167` (`calculate_recipe_cost`)
- **Called by:** `GET/POST /api/v1/menu/<item_id>/recipe` (`backend/routes/menu.py`)
- **Database Sources:** `recipes` (`quantity`, `unit_cost`) -> writes back to `menu_items` (`cost_price`, `cost`)
- **Exact Formula:**
  $$\text{Plate Cost} = \text{round}\left(\sum_{k=1}^{M} (\text{quantity}_k \times \text{unit\_cost}_k),\ 2\right)$$
- **Assumptions & Limitations:**
  - Assumes `unit_cost` is expressed in the exact same unit as `quantity` (no automatic `g <-> kg` or `ml <-> l` unit conversion!).
  - Does not account for cooking yield loss / trim waste / packaging cost unless manually added as ingredient rows.
  - Per-item enrichments in `backend/routes/menu.py#L52-L53`:
    - `unit_margin = round(price - cost, 2)`
    - `food_cost_pct = round((cost / price * 100), 1) if price > 0 else 0.0`

### 17.4 What-If Profit Impact Simulation
- **Source:** `backend/services/money_engine.py#L169-L240` (`simulate_profit_impact`)
- **Called by:** `POST /api/v1/simulation/run` (`backend/routes/simulation.py`)
- **Database Source:** Sum of up to 30 most recent `daily_financials` rows (`order("date", desc=True).limit(30)`), or explicit `baseline_financials` payload.
- **Exact Formulas:**
  $$\text{Base Prime} = \text{round}(\text{Base COGS} + \text{Base Labor},\ 2), \qquad \text{Base Margin} = \text{round}(\text{Base Sales} - \text{Base Prime},\ 2)$$
  $$m_p = 1 + \frac{\Delta_{\text{price}}}{100}, \qquad m_c = 1 + \frac{\Delta_{\text{inflation}}}{100}, \qquad m_l = 1 + \frac{\Delta_{\text{labor}}}{100}$$
  $$\text{Proj Sales} = \text{round}(\text{Base Sales} \times m_p,\ 2), \quad \text{Proj COGS} = \text{round}(\text{Base COGS} \times m_c,\ 2), \quad \text{Proj Labor} = \text{round}(\text{Base Labor} \times m_l,\ 2)$$
  $$\text{Proj Prime} = \text{round}(\text{Proj COGS} + \text{Proj Labor},\ 2), \qquad \text{Proj Prime \%} = \begin{cases} \text{round}\left(\dfrac{\text{Proj Prime}}{\text{Proj Sales}} \times 100,\ 2\right) & \text{if } \text{Proj Sales} > 0 \\ 0.0 & \text{otherwise} \end{cases}$$
  $$\text{Proj Margin} = \text{round}(\text{Proj Sales} - \text{Proj Prime},\ 2)$$
  $$\text{Margin Delta} = \text{round}(\text{Proj Margin} - \text{Base Margin},\ 2), \qquad \text{Margin Delta \%} = \begin{cases} \text{round}\left(\dfrac{\text{Margin Delta}}{|\text{Base Margin}|} \times 100,\ 2\right) & \text{if } \text{Base Margin} \neq 0 \\ 0.0 & \text{otherwise} \end{cases}$$
- **Assumptions & Limitations:**
  - Assumes **zero price elasticity of demand** (raising menu prices by +30% assumes 0% drop in customer order volume).
  - Treats `limit(30)` rows as a "Monthly" baseline even if the restaurant has only logged 1, 3, or 7 days (never normalizes `(sum / count) * 30`).
  - Frontend `simulation.js#L84-L128` runs local preview against 1-day `dashboard.state.financials` instead of the 30-day baseline, causing numbers to jump 300ms after every slider movement.

### 17.5 Customer Order Pricing
- **Source:** `backend/routes/orders.py#L320-L339` (`place_order`)
- **Exact Formulas:**
  $$\text{line\_total}_i = \text{round}(\text{unit\_price}_i \times \text{qty}_i,\ 2), \qquad \text{subtotal} = \text{total} = \text{round}\left(\sum_i \text{line\_total}_i,\ 2\right)$$
- **Notes:** Strictly server-derived from `menu_items.selling_price` (fallback `price`); ignores client prices. Does not compute sales tax, service charge, discounts, or delivery charges (`subtotal` always equals `total`).

---

## 18. Analytics & Dashboards

| Dashboard / Visual Component | Source File | Data Source | Metrics & Visuals | Limitations |
|---|---|---|---|---|
| **KPI Summary Strip** | `frontend/js/dashboard.js#L60-L126` | `GET /api/v1/daily-financials` (latest row only) | Gross Sales, COGS (+ % of sales), Labor (+ % of sales), Total Prime Cost | Shows only the single most recent logged date; no date selector, no period comparison (WoW / MoM), no Average Order Value (AOV) from `orders`. |
| **Prime Cost Health Gauge** | `frontend/js/dashboard.js#L84-L112`, `index.html#L109-L131` | `GET /api/v1/daily-financials` | Animated horizontal bar (`0%..100%`) with 60% target divider pin and `HEALTHY`/`ALERT`/`NO DATA` pill | `NO_DATA` renders with red `status-alert` class; initial HTML hardcodes `width: 59%`. |
| **7-Day Gross Sales Trend Chart** | `frontend/js/dashboard.js#L132-L358` | `GET /api/v1/daily-financials` (`history`, max 7 rows) | Custom inline SVG bar chart + smooth cubic Bezier gold trend line + gradient area + interactive hover/touch tooltip (Sales, COGS %, Labor %, Prime Cost %) + 7-Day Total & Daily Avg pills | Strictly capped at 7 rows (`engine.py#L33`); no 30-day/90-day toggle; no CSV/PDF export. |
| **Kasavana-Smith Matrix Board** | `frontend/js/matrix.js`, `index.html#L251-L337` | `GET /api/v1/menu-matrix` | ACM chip, 70% Popularity Hurdle chip, Menu Breadth count, quadrant tabs, naturally sorted dish cards with Volume, Plate Cost, Food Cost %, Total Profit, static quadrant strategy text | Puzzles quadrant omitted from DOM; no 2D scatter plot (margin vs volume); static text recommendations only. |
| **What-If Profit Forecast Panel** | `frontend/js/simulation.js`, `index.html#L383-L476` | `POST /api/v1/simulation/run` | Hero Projected Margin Delta + 5-row Baseline vs Projected comparison table | No scenario saving/comparison, no break-even chart, no PDF/report export. |
| **Live Orders & KDS Monitoring** | `frontend/js/orders.js`, `frontend/js/led.js` | `GET /api/v1/orders`, `GET /api/v1/public/restaurants/<id>/led` | Pending order badge, status-filtered order cards, 3-column LED Kanban board with live per-order elapsed timers | No kitchen prep-time analytics, no daily order revenue summary, no hourly peak-order heatmap. |

---

## 19. AI & Automation

### 19.1 Verified AI Implementation (Menu Screenshot Vision Extraction)
- **File:** `backend/services/menu_scanner.py#L295-L363`
- **Provider & Model:** Google Gemini REST API — **`gemini-2.0-flash`** (`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent`).
- **Trigger:** `POST /api/v1/menu/scan` when `image_bytes` is provided and neither `candidate_items` nor `ocr_text` yielded results, AND `GEMINI_API_KEY` or `GOOGLE_API_KEY` is present in the server environment (`menu_scanner.py#L350-L357`).
- **Prompt Template (`menu_scanner.py#L299-L304`):**
  > *"Extract every menu item from this restaurant menu image. Return ONLY a valid JSON object with key 'items', where each element has: 'name' (string), 'category' (string), 'selling_price' (number), 'cost_price' (number, estimate 30% of selling_price if unknown), and 'description' (string, ingredients/combo details or size pricing)."*
- **Request Format:** `httpx.post` (30s timeout) with base64 `inline_data` + `generationConfig.responseMimeType = "application/json"`.
- **Output Normalization:** Every item passes through `_normalize_extracted_item()` (`menu_scanner.py#L55-L92`), validating non-empty name, finite non-negative `selling_price`, and defaulting `cost_price` to `selling_price * 0.32` if omitted.
- **Error Handling & Fallback:** Exceptions are logged as warnings (`type(exc).__name__` only) and return `{ source: "none", count: 0, items: [] }`. On the frontend (`frontend/js/menu.js#L390-L400`), receiving 0 items triggers a client-side fallback: dynamically loads **Tesseract.js v5** (`eng` model) from jsDelivr CDN, extracts raw OCR text in-browser, and re-posts `ocr_text` to `/api/v1/menu/scan` to run the deterministic regex parser (`parse_menu_text()`).
- **Important Note:** Although the docstring of `menu_scanner.py#L5` mentions *"Gemini Vision / OpenAI Vision"*, **OpenAI Vision is NOT implemented anywhere in the codebase** — only Gemini 2.0 Flash is coded. Also, `GEMINI_API_KEY` / `GOOGLE_API_KEY` are **not listed in `.env.example` or `render.yaml`**; whether a key is configured in live production cannot be verified in read-only mode.

### 19.2 Recommendations & Rule-Based Intelligence
- **Matrix Action Recommendations (`backend/services/money_engine.py#L112-L127`):** Strictly deterministic 4-string lookup table by Kasavana-Smith quadrant (not AI-generated).
- **Financial Guardrails (`frontend/index.html#L201-L245`):** Static HTML informational cards (not dynamic AI insights).

### 19.3 Automation, Background Jobs & Notifications
- **Background Jobs / Queues / Cron / Automated Reports:** **None implemented** (no Celery, RQ, APScheduler, Vercel Cron, or email/SMS report dispatchers).
- **Client-Side Polling Automations:**
  - `app.js#L206`: `GET /health` every `30,000 ms`.
  - `orders.js#L66`: `GET /api/v1/orders?limit=100` every `5,000 ms` (paused when `document.hidden`) with Web Audio beep + toast on newly arrived `pending` orders.
  - `led.js#L443`: `GET /api/v1/public/restaurants/<id>/led` every `3,000 ms` with Web Audio chimes (`880Hz` new pending, `1046Hz` newly ready) and `1,000 ms` clock/elapsed ticker.
  - `customer-order.js#L599`: `GET /api/v1/public/orders/<id>` every `2,500 ms` (while modal is open) with status-specific Web Audio chimes + `navigator.vibrate()` haptic alerts.
- **Database Triggers:** Automatic `selling_price <-> price` / `cost_price <-> cost` sync (`trg_sync_menu_item_prices`) and `updated_at` maintenance on `menu_items`, `recipes`, and `orders`.

---

## 20. Third-Party Integrations

| Provider / Service | Status | Purpose | Configuration / Auth | Files | Limitations / Notes |
|---|---|---|---|---|---|
| **Supabase (PostgreSQL + GoTrue Auth)** | **Functional (Core)** | Primary database (via PostgREST) and user authentication/JWT verification | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (supports both legacy JWT keys and modern `sb_secret_*` / `sb_publishable_*` opaque keys) | `backend/services/supabase_client.py`, `backend/middleware/auth.py`, `backend/routes/*.py` | Supabase Storage is listed in `README.md#L13` and `.env.example#L11` but is **never used** in code. |
| **Google Gemini Vision API (`gemini-2.0-flash`)** | **Implemented (Optional / Env-Gated)** | Extracts structured menu items from uploaded menu screenshots | `GEMINI_API_KEY` or `GOOGLE_API_KEY` passed as query param `?key=...` | `backend/services/menu_scanner.py#L295-L357` | Missing from `.env.example` & `render.yaml`; unverified whether enabled in live Vercel production. |
| **jsDelivr CDN (`tesseract.js@5`)** | **Functional (Fallback)** | In-browser OCR fallback when server Vision API is unconfigured or returns empty | None (public CDN script injection) | `frontend/js/menu.js#L351` | Loaded dynamically without Subresource Integrity (`integrity`) hash. |
| **Vercel (Hosting + Serverless Python)** | **Functional (Active Production)** | Serves static frontend and Flask WSGI API via `/api/index.py` | `vercel.json`, `api/index.py` | `vercel.json`, `api/index.py` | Production URL referenced in HTML meta tags: `https://restaurant-money-engine.vercel.app`. |
| **Render (Python Web Service)** | **Configured (Alternative/Legacy)** | Blueprint IaC for Gunicorn backend hosting | `render.yaml`, `Procfile` | `render.yaml`, `Procfile` | `frontend/js/api.js#L10` explicitly ignores stored `onrender.com` overrides, indicating migration to unified Vercel hosting. |
| **Stripe / PayPal / JazzCash API / Easypaisa API / Bank APIs** | **Not Implemented (Manual Transfer Only)** | — | — | `orders.py` (`payment_details` JSONB + `payment_ref` text) | Bank Transfer & JazzCash/Easypaisa are **manual offline instructions** displayed to customers; no payment gateway SDK, checkout session, or webhook exists. |
| **POS Systems (Toast, Square, Clover, etc.)** | **Not Found** | — | — | None | Daily financials and menu sales volumes are entered manually or seeded. |
| **Email / SMS / WhatsApp / Social / Review Platforms / Webhooks** | **Not Found** | — | — | None | Zero integrations exist. |

---

## 21. Subscriptions & Billing

**Overall Status: COMPLETELY MISSING (0% Implemented).**

| Billing / SaaS Monetization Capability | Status | Evidence |
|---|---|---|
| Pricing Plans / Tiers | **Not Found** | No `plans`, `subscriptions`, or `billing` tables in `database/schema.sql` or `migrations/001..005`. |
| Checkout / Payment Gateway (Stripe/Paddle/LemonSqueezy) | **Not Found** | Zero payment provider SDKs in `requirements.txt` or `frontend/js/`. |
| Billing Webhooks | **Not Found** | Zero webhook routes in `backend/routes/`. |
| Free Trials / Upgrades / Downgrades / Cancellations / Renewals | **Not Found** | Any user calling `POST /api/v1/auth/signup` receives unrestricted permanent access to all endpoints. |
| Usage Limits / Quotas / Feature Gating | **Not Found** | Only technical payload caps exist (`MAX_BULK_ITEMS=500`, `MAX_INGREDIENTS=200`, `MAX_LINES=50`, `MAX_QTY=50`). No plan-based limits (e.g., max menu items, max tables, max orders/month). |
| Invoices / Refunds / Payment Failure Handling | **Not Found** | No invoicing or billing UI exists anywhere in `frontend/index.html`. |

---

## 22. Admin & Platform Management

**Overall Status: COMPLETELY MISSING (No Super-Admin / SaaS Control Plane).**

| Admin Capability | Status | Evidence |
|---|---|---|
| Platform Super-Admin Dashboard | **Not Found** | No `/admin` route, blueprint, or HTML page exists. |
| Tenant / Restaurant Directory & Impersonation | **Not Found** | Backend strictly scopes every request to `g.restaurant_id`; no cross-tenant platform listing API exists. |
| Team / Staff User Management (Invite, Assign Role, Revoke) | **Not Found** | `profiles.role` supports `owner`, `admin`, `manager`, `member`, and `auth.py#L156` supports username-style login (`@kitchen.restaurant.local`), but **no API or UI exists to create, list, edit, or deactivate staff accounts** under a restaurant! |
| Restaurant Settings Management | **Partial (Payment Details Only)** | Owners can edit `restaurants.payment_details` (`GET/PUT /api/v1/orders/payment-settings`), but cannot update restaurant `name`, `currency`, logo, or prime cost target via UI/API. |
| Platform Analytics / Audit Logs / Error Monitoring | **Not Found** | No Sentry/Datadog/OpenTelemetry integration; only Python `logging` (`current_app.logger`) to stdout/stderr. |

---

## 23. Security Audit

> **Read-Only Notice:** All findings below are documented strictly from source code inspection. No fixes were applied, and all credential values present in frontend files are strictly **REDACTED**.

### 23.1 Summary of Security Findings

| ID | Severity | Category | File Path & Lines | Risk & Evidence | Recommended Fix |
|---|---|---|---|---|---|
| **SEC-01** | **CRITICAL** | Hardcoded Credentials & Unauthenticated Auto-Login | `frontend/js/app.js#L28-L58`, `frontend/js/led.js#L24-L25,L83-L107,L434`, `frontend/led.html#L72,L77` | Production owner email and password (`[REDACTED]`) are hardcoded in public client-side JS and HTML `value="..."` attributes. Furthermore, `app.js` and `led.js` automatically call `POST /api/v1/auth/login` on page load for any anonymous visitor, granting full owner read/write/delete access to financials, menu items, recipes, payment bank account details, and live orders! | Immediately rotate the affected Supabase user password, remove all hardcoded credentials and `autoConnectDefaultWorkspace()` / `tryAutoConnect()` logic from frontend code, and require explicit authentication. |
| **SEC-02** | **CRITICAL** | RLS Privilege Escalation & Cross-Tenant Hijacking (`profiles`) | `database/migrations/003_row_level_security.sql#L59-L68`, `database/schema.sql#L191-L197` | `tenant_update_profiles` allows `FOR UPDATE USING (id = auth.uid()) WITH CHECK (id = auth.uid())` without preventing changes to `restaurant_id` or `role`. Similarly, `tenant_insert_profiles` allows setting arbitrary `restaurant_id` and `role='owner'`. If an attacker uses the Supabase anon key + their own user JWT directly against Supabase PostgREST, they can update their own `profiles.restaurant_id` to any victim's UUID (which is publicly visible in QR menu URLs `order.html?r=<uuid>`) and read/modify all victim financials and orders! | Remove user `INSERT`/`UPDATE` policies on `profiles` (provision exclusively via service-role backend/triggers), or enforce a trigger/policy forbidding mutations to `restaurant_id` and `role`. |
| **SEC-03** | **HIGH** | JWT Access Token Exposed in URL Query String | `frontend/js/orders.js#L397-L402`, `frontend/js/led.js#L10,L39-L41` | Clicking "Open Kitchen Screen" or "Open Live LED Screen" opens `led.html?r=<uuid>&token=<SUPABASE_JWT>`. URL query parameters are recorded in browser history, proxies, Vercel logs, and `Referer` headers, and `led.js` never strips `?token=` via `history.replaceState`. | Share auth via same-origin `localStorage` (already used on same origin) or issue a scoped short-lived one-time KDS exchange code / dedicated kitchen device token instead of passing the owner JWT in URLs. |
| **SEC-04** | **HIGH** | Multi-Threaded Auth Header Race Condition on Singleton Supabase Client | `backend/services/supabase_client.py#L59-L70`, `backend/routes/auth.py#L101-L107,L163-L169` | All requests share one global `supabase` client instance. Calling `supabase.auth.sign_in_with_password()` mutates internal session headers on that shared client until `restore_service_role_auth(supabase)` runs in `finally:`. Under multi-threaded Gunicorn (`render.yaml` specifies `--threads 4`), concurrent requests during a login/signup can execute DB queries under the wrong auth context or fail. | Instantiate an ephemeral per-call Supabase client (with anon key) for `sign_in_with_password()`, keeping the service-role singleton immutable and read-only for headers. |
| **SEC-05** | **HIGH** | Missing Role-Based Access Control (RBAC) Enforcement | `backend/middleware/auth.py#L99`, all `backend/routes/*.py` | `g.role` is populated from `profiles.role`, but zero endpoints check it. Because the backend runs with `SUPABASE_SERVICE_ROLE_KEY` (bypassing DB RLS), any `member` or kitchen staff user can overwrite bank payment details, delete the entire menu, or read/modify daily financials. | Add a `@require_roles("owner", "admin")` decorator and apply it to sensitive financial, menu mutation, and payment-settings routes; create a restricted `kitchen` role limited to `GET /orders` and `PUT /orders/<id>/status`. |
| **SEC-06** | **HIGH** | Stored / Reflected DOM XSS in Toast Notifications | `frontend/js/api.js#L194-L197` | `showToast(message, type)` uses `toast.innerHTML = ... ${message} ...` without escaping HTML. User-controlled values (e.g., `name`, `res.restaurant.name`, server error messages) are passed directly into `showToast` across `app.js`, `menu.js`, `orders.js`. Because the Supabase JWT is stored in `localStorage`, XSS enables immediate token theft. | Replace `innerHTML` with `document.createElement("span")` + `.textContent = message`. |
| **SEC-07** | **MEDIUM** | Overly Permissive Production Default CORS Wildcard Regex | `backend/config.py#L65-L69` | When `CORS_ORIGINS` is unset in production, Flask-CORS allows `r"https://.*\.vercel\.app"`, permitting **any** third-party attacker-hosted `*.vercel.app` site to issue cross-origin API requests. | Remove the broad `.*\.vercel\.app` regex; require an explicit exact origin allow-list in `CORS_ORIGINS`. |
| **SEC-08** | **MEDIUM** | Unauthenticated Signup Spam & Missing Auth Rate Limiting | `backend/routes/auth.py#L17-L50,L145-L176` | `POST /api/v1/auth/signup` has `email_confirm: True` and zero rate limiting/CAPTCHA, allowing automated bots to spam unlimited Supabase Auth users and `restaurants` rows. `POST /api/v1/auth/login` also lacks rate limiting, enabling credential-stuffing attacks. | Add edge/Redis rate limiting on `/api/v1/auth/*`, enforce email confirmation or CAPTCHA on signup, and strengthen password policy (`>= 8–12` chars). |
| **SEC-09** | **MEDIUM** | In-Memory Rate Limiter Bypassable via `X-Forwarded-For` & Serverless Cold Starts | `backend/routes/orders.py#L36-L68,L295` | `place_order` relies on process-local `_recent_orders` (resets across serverless/worker instances) and trusts the first IP in `X-Forwarded-For` (`L66`), which an attacker can spoof with random IPs on every request to flood a restaurant's KDS with fake orders. | Enforce distributed rate limiting (Vercel Edge/WAF or Upstash Redis) using the platform-trusted client IP header (`x-real-ip` / `x-vercel-forwarded-for`). |
| **SEC-10** | **MEDIUM** | Unbounded Upload / Payload Size (`DoS` Risk) | `backend/app.py`, `backend/routes/menu.py#L126,L147` | Flask `MAX_CONTENT_LENGTH` is not set. `POST /api/v1/menu/scan` calls `uploaded.read()` and `base64.b64decode(b64_raw)` without any byte-size or MIME validation, exposing serverless memory (OOM) and Gemini Vision API quota abuse. | Set `app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024` (5 MB) and validate image MIME types/magic bytes before forwarding to Gemini. |
| **SEC-11** | **MEDIUM** | Dynamic Third-Party Script Loading Without SRI & Missing CSP | `frontend/js/menu.js#L351`, `backend/app.py#L35-L40` | `tesseract.js@5` is dynamically loaded from jsDelivr without an `integrity` hash or `crossorigin` attribute, and responses omit a `Content-Security-Policy` header. | Pin exact version with SRI hash (or self-host) and add a strict `Content-Security-Policy` response header. |
| **SEC-12** | **LOW** | Gemini API Key Passed in URL Query Parameter | `backend/services/menu_scanner.py#L298` | `?key={api_key}` in the outbound URL risks leaking the API key into HTTP client debug logs or proxy traces if ever logged. | Pass the key via the `x-goog-api-key` request header instead of the URL query string. |
| **SEC-13** | **LOW** | JWT Stored in `localStorage` & No Server-Side Logout | `frontend/js/api.js#L69`, `frontend/js/app.js#L343` | Access token persists in `localStorage` across sessions without `HttpOnly` cookie protection and is never revoked server-side on sign-out. | Consider `HttpOnly; Secure; SameSite=Lax` cookies via backend session proxy and add a `/api/v1/auth/logout` revocation route. |
| **SEC-14** | **LOW** | Public KDS LED Feed Exposes Customer `notes` & `payment_ref` | `backend/routes/orders.py#L495-L509` | `GET /api/v1/public/restaurants/<id>/led` is unauthenticated by UUID (same UUID printed on every table QR code) and returns order `notes` and bank/wallet `payment_ref` transaction IDs. Anyone scanning a table QR can view all active tables' orders and bank transfer references. | Omit `payment_ref` from the public LED feed, or require a separate KDS screen secret/auth token for the LED feed. |

### 23.2 Verified Security Strengths
- **Parameterized Queries:** All DB access uses PostgREST query builders (`.eq()`, `.in_()`, `.insert()`, `.update()`) — **no raw SQL string interpolation** (SQL injection surface is minimal).
- **Server-Side Order Pricing:** `place_order` completely ignores client prices and totals, recomputing every line from active `menu_items` rows scoped to the QR's `restaurant_id`.
- **No Cost Leakage on Public Menu:** `public_menu` selects only `id, name, category, selling_price, price` — never exposes `cost`, `cost_price`, or margin.
- **Strict Error Masking:** `database_error_response()` and `@require_auth` never return raw exception messages or stack traces to clients (verified by `test_phase1_remediation.py`).
- **Safe DOM Rendering on Public Pages:** `customer-order.js`, `led.js`, and `orders.js` use `document.createElement` + `textContent` exclusively (zero `innerHTML`, enforced by `test_orders.py`).
- **Production Config Hardening:** `validate_production_config()` refuses to boot in production with a missing/short/placeholder `SECRET_KEY`; `DEBUG` is forced `False` in production; `X-Content-Type-Options`, `X-Frame-Options`, `HSTS`, and `Referrer-Policy` headers are set on every response.
- **Secret Hygiene in Git:** `.gitignore` ignores `.env`, `.env.local`, `.env*`, `*.pem`, `*.key`, and `.vercel`.

---

## 24. Performance & Scalability

| Area | Evidence / File Path | Bottleneck / Risk | Scalability Impact |
|---|---|---|---|
| **Unbounded `item_sales_logs` Full Scan** | `backend/routes/engine.py#L160-L165` | `GET /api/v1/menu-matrix` fetches EVERY `item_sales_logs` row ever recorded for the tenant into Python memory and aggregates in a loop (`volume_map`), with no date filter, pagination, or SQL `SUM() GROUP BY`. | As a restaurant accumulates tens of thousands of sales log rows, PostgREST default row limits (typically 1,000 rows in Supabase!) will **silently truncate sales data** and skew the Matrix, while memory & latency spike. |
| **Per-Request Double Auth Overhead** | `backend/middleware/auth.py#L59-L85` | Every authenticated API call makes **2 synchronous remote HTTPS calls** to Supabase (`auth.get_user(token)` + `SELECT FROM profiles`) before executing the route's own DB queries. | With 5 concurrent modules loading on page boot (`app.js#L90`) + 5s polling (`orders.js`), each active dashboard tab triggers heavy sequential Supabase network latency (300–800ms+ per poll). |
| **Aggressive Frontend Polling Loops** | `orders.js#L9` (5s), `led.js#L27` (3s), `customer-order.js#L599` (2.5s), `app.js#L206` (30s) | All real-time updates rely on HTTP polling instead of Supabase Realtime WebSockets or SSE. Worse, `orders.js#L146` triggers an extra `GET /api/v1/orders/payment-settings` on **every 5s order poll** (2 authenticated requests = 6 Supabase queries every 5 seconds per open owner tab!). | High Vercel Serverless Function invocation counts and Supabase API quota consumption under concurrent dining-room traffic (e.g., 50 guests polling every 2.5s = 1,200 API invocations/minute). |
| **Oversized Favicon / Brand Assets** | `frontend/assets/logo.svg` (**940.7 KB**), `frontend/assets/logo.png` (**705.2 KB**) | `logo.svg` embeds the entire uncompressed base64 PNG inside an SVG tag, and `logo.png` is loaded in navbar & footer at `48x48px` despite being a 705 KB file. | Wastes ~1.6 MB of mobile bandwidth on initial QR menu load (`order.html`) for diners on cellular connections. |
| **Missing Pagination on Menu & Matrix** | `backend/routes/menu.py#L85-L92`, `backend/routes/engine.py#L154-L159` | Full table fetch of all `menu_items` (including inactive/archived items) with no pagination; Supabase PostgREST caps responses at 1,000 rows by default. | Adequate for typical single-restaurant menus (50–300 items), problematic for enterprise chains or multi-year archives. |
| **Dual Flask Initialization on Serverless Cold Start** | `api/index.py#L1-L2`, `backend/app.py#L73` | Importing `create_app` from `backend.app` executes `app = create_app()` at module level, and `api/index.py` calls `create_app()` a second time. | Minor cold-start overhead on Vercel Serverless Functions. |
| **Missing `Cache-Control` Headers on Static Assets** | `vercel.json` | No custom `headers` block in `vercel.json` for long-term immutable caching of CSS/JS/images (relying solely on Vercel defaults and `?v=3` query strings on logos). | Suboptimal repeat-visit caching for CSS/JS assets. |

---

## 25. Testing & Quality

### 25.1 Verified Test Execution Results
Executed read-only on 2026-12-01 using `.venv\Scripts\python -m unittest discover -s tests -p "test_*.py" -v`:
- **Result:** **106 / 106 tests PASSED** in **2.779s** (0 failures, 0 errors, 0 skipped).
- **Frontend JS Syntax Check:** All 9 files in `frontend/js/*.js` passed `node -c` cleanly.

### 25.2 Test Suite Breakdown

| Test File | Test Count | Scope & Coverage | Verification Type |
|---|---|---|---|
| `tests/test_phase1_remediation.py` | 37 | Fail-closed auth (missing profile / missing `restaurant_id` -> 403), cross-tenant isolation across endpoints, recipe ownership verification & rollback on failed delete, DB error 500/503 masking, simulation 422 no-baseline guard, zero-sales prime cost edge cases, production `SECRET_KEY` startup validation | Mocked in-memory `FakeDB` + `Flask.test_client()` + subprocess boot test |
| `tests/test_orders.py` | 30 | Public QR menu (no cost leak), server-side order pricing & duplicate line merging, foreign/inactive item rejection (409), input validation, order header rollback on line failure, IP rate limiting (429), order tracking privacy, owner orders isolation & status updates, public LED board, payment methods + `payment_ref` + `payment_settings` roundtrip, static checks on `order.html`/`led.html`/`index.html` | Mocked in-memory `FakeSupabase` + static HTML/JS assertions |
| `tests/test_migrations.py` | 11 | Static regex verification of `001_core_schema.sql`, `002_recipes.sql`, `003_row_level_security.sql`, `schema.sql`, and UUID validity in `seed_demo_data.py` | Static text/regex inspection (does **not** run against PostgreSQL) |
| `tests/test_phase2.py` | 6 | `calculate_prime_cost`, `calculate_menu_matrix`, 401 checks, authenticated engine routes, opaque `sb_secret_*` Supabase key adapter | Unit + `MagicMock` |
| `tests/test_phase3.py` | 6 | `calculate_recipe_cost`, `simulate_profit_impact`, 401 checks, menu CRUD, recipe upsert, simulation endpoint | Unit + `MagicMock` |
| `tests/test_phase4_auth_and_live_frontend.py` | 6 | Signup/login/validation/fail-closed profile lookup, `GET /api/v1/daily-financials` empty/populated, static check ensuring no `DEMO_STORE` or `__isFallback` in frontend JS | `MagicMock` + static JS/HTML check |
| `tests/test_phase5_production.py` | 6 | Gunicorn app factory, security headers (on 200 and 401), CORS allowed vs blocked origin, production debug disabled | `Flask.test_client()` |
| `tests/test_menu_scan.py` | 4 | 50-item Pizza Club OCR fixture parser (`parse_menu_text`), multipart/JSON `/api/v1/menu/scan`, `/api/v1/menu/bulk` + CRUD description packing, static check that menu items aren't hardcoded | Unit + `MagicMock` + static scan |

### 25.3 Testing & Code Quality Gaps
1. **Zero Real PostgreSQL / RLS Integration Tests:** All DB tests use in-memory Python mocks (`FakeDB` / `FakeSupabase` / `MagicMock`). Consequently, the `UNIQUE(restaurant_id, date)` duplicate-insert crash (`engine.py#L127`), missing `005_payment_details.sql` in `schema.sql`, and the `profiles` RLS privilege escalation bug were never caught by tests.
2. **Untested Error Path (`PUT /api/v1/menu/<id>` description-only):** No test sends a `PUT` request containing `description` without `name`, leaving the `NameError` at `backend/routes/menu.py#L327` completely undetected.
3. **Zero Frontend Automated Tests:** No Playwright/Cypress E2E tests and no Vitest/Jest unit tests (only string-search static checks in Python). Hence UI regressions (e.g., `orders.js` 5s payment form overwrite, missing Puzzles quadrant container, negative margin `+-Rs.`, simulation baseline jump) went uncaught.
4. **No CI/CD, Linter, or Type Checker:** No `.github/workflows/`, no `ruff`/`flake8`/`black`/`mypy`/`eslint`/`prettier` configuration.
5. **Untested Gemini Vision Path:** `_extract_via_gemini_vision()` (`menu_scanner.py#L295-L320`) has zero unit tests (even mocked).

---

## 26. Deployment & Environment

### 26.1 Deployment Configurations Verified in Repo
1. **Vercel Unified Deployment (`vercel.json`, `api/index.py`, `requirements.txt`):**
   - `version: 2`, `framework: null`.
   - Rewrites:
     - `/api/(.*)` -> `/api/index.py` (Vercel Python Serverless Function running Flask WSGI app).
     - `/health` -> `/api/index.py`.
     - `/` -> `/frontend/index.html`.
     - `/(.*)` -> `/frontend/$1`.
   - Active production domain referenced in `frontend/index.html#L13-L14` and `frontend/order.html#L13`: `https://restaurant-money-engine.vercel.app`.
2. **Render Backend Deployment (`render.yaml`, `Procfile`, `backend/requirements.txt`):**
   - Web service `restaurant-money-engine-api` (Python, Starter plan, Oregon region).
   - Build: `pip install -r backend/requirements.txt`.
   - Start: `gunicorn "backend.app:create_app()" --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`.
   - Health check: `GET /health`.
3. **Docker / Containers:** Not configured (`Dockerfile` absent).

### 26.2 Environment Variables Inventory (from `.env.example`, `backend/config.py`, `menu_scanner.py`, `render.yaml`)

| Variable | Required? | Used In | Notes |
|---|---|---|---|
| `FLASK_ENV` | Recommended (`production`) | `backend/config.py#L47` | Forces `DEBUG=False` and triggers `SECRET_KEY` validation when `production`. |
| `FLASK_DEBUG` | Dev only | `backend/config.py#L53` | Ignored in production. |
| `PORT` / `HOST` | Optional (`5000` / `0.0.0.0`) | `backend/config.py#L45-L46` | Local Flask server bind settings. |
| `SECRET_KEY` | **Mandatory in production (>=32 chars)** | `backend/config.py#L19-L35,L57` | Validated at startup; ephemeral random hex generated in dev. |
| `CORS_ORIGINS` | Recommended | `backend/config.py#L62-L78` | Comma-separated origins; falls back to `*.vercel.app` regex in prod. |
| `SUPABASE_URL` | **Mandatory** | `backend/config.py#L81`, `supabase_client.py` | Supabase project REST/Auth base URL. |
| `SUPABASE_SERVICE_ROLE_KEY` | **Mandatory** (backend) | `backend/config.py#L84`, `supabase_client.py` | Used for all backend queries and `auth.admin` signup/rollback. Supports legacy JWT and `sb_secret_*` keys. |
| `SUPABASE_ANON_KEY` / `SUPABASE_KEY` | Fallback | `backend/config.py#L82-L86` | Fallback keys if service-role key absent. |
| `DATABASE_URL` | **Unused in code** | `backend/config.py#L87` | Loaded into `Config`, never referenced anywhere in Python. |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | Optional (Vision AI) | `backend/services/menu_scanner.py#L351` | Undocumented in `.env.example` and `render.yaml`. |

### 26.3 Deployment Limitations & Risks
- **Vercel Serverless Execution Limits:** In-memory rate limiting (`orders.py`) does not persist across serverless instances/cold starts. Long Gemini Vision calls (`timeout=30.0`) may hit Vercel Hobby 10s function timeout if on Hobby tier (plan tier unverified).
- **Documentation Drift:** `README.md` still describes an older split Vercel+Render architecture, lists `frontend/css/style.css` as "Executive Dark Theme" (now Warm Restaurant Cream/Maroon/Gold theme), references a non-existent `database/migrations/003_recipes.sql` (actual file is `002_recipes.sql`), and omits `/api/v1/auth/*`, `/api/v1/menu/scan`, `/api/v1/menu/bulk`, `/api/v1/orders/*`, and `/api/v1/public/*`.

---

## 27. System Architecture

```mermaid
flowchart TB
    subgraph Clients["Client Applications (Zero-Build Vanilla HTML/CSS/ES6)"]
        OwnerUI["Owner Financial Cockpit (frontend/index.html + 7 JS modules)"]
        GuestUI["Guest QR Ordering App (frontend/order.html + customer-order.js)"]
        LedUI["Kitchen / Hall LED Display (frontend/led.html + led.js)"]
    end

    subgraph Edge["Vercel Edge / Hosting Layer (vercel.json)"]
        Static["Static Asset Server (/frontend/*)"]
        Serverless["Python Serverless WSGI (api/index.py -> backend.app:create_app)"]
    end

    subgraph FlaskAPI["Flask Backend (backend/)"]
        MW["Middleware: CORS, Security Headers, @require_auth, current_restaurant_id, Error Masking"]
        AuthBP["auth_bp (/api/v1/auth)"]
        EngineBP["engine_bp (/api/v1/daily-financials, /menu-matrix)"]
        MenuBP["menu_bp (/api/v1/menu, /scan, /bulk, /recipe)"]
        SimBP["simulation_bp (/api/v1/simulation/run)"]
        OrdersBP["orders_bp (/api/v1/orders/*) & public_bp (/api/v1/public/*)"]
        HealthBP["health_bp (/health)"]
        MoneySvc["money_engine.py (Prime Cost, Kasavana-Smith, BOM, Simulation)"]
        ScanSvc["menu_scanner.py (Regex OCR Parser + Gemini Vision)"]
        SbClient["supabase_client.py (Singleton Service-Role SDK)"]
    end

    subgraph External["External Cloud Services"]
        SupabaseAuth["Supabase GoTrue Auth (auth.users & JWT)"]
        SupabaseDB["Supabase PostgreSQL 14+ (8 public tables + RLS)"]
        GeminiAPI["Google Gemini 2.0 Flash Vision API (Optional)"]
        JsDelivr["jsDelivr CDN (tesseract.js@5 Fallback)"]
    end

    OwnerUI -->|HTTPS JSON + Bearer JWT| Serverless
    GuestUI -->|HTTPS JSON Public| Serverless
    LedUI -->|HTTPS JSON Public + Bearer JWT| Serverless
    OwnerUI -->|Lazy OCR Fallback| JsDelivr
    OwnerUI & GuestUI & LedUI -->|HTML/CSS/JS/Assets| Static

    Serverless --> MW
    MW --> AuthBP & EngineBP & MenuBP & SimBP & OrdersBP & HealthBP
    EngineBP & MenuBP & SimBP --> MoneySvc
    MenuBP --> ScanSvc
    ScanSvc -.->|Optional if GEMINI_API_KEY set| GeminiAPI
    AuthBP & EngineBP & MenuBP & SimBP & OrdersBP --> SbClient
    SbClient -->|PostgREST HTTPS| SupabaseDB
    SbClient -->|GoTrue HTTPS| SupabaseAuth
```

---

## 28. Complete Workflows

### 28.1 Authentication & Restaurant Onboarding Workflow

```mermaid
sequenceDiagram
    actor Owner
    participant UI as index.html + app.js
    participant API as backend/routes/auth.py
    participant Auth as Supabase GoTrue Auth
    participant DB as Supabase Postgres

    Owner->>UI: Submit Signup (email, password, restaurant_name)
    UI->>API: POST /api/v1/auth/signup (currency="PKR")
    API->>Auth: admin.create_user(email_confirm=True)
    Auth-->>API: user_id
    API->>DB: INSERT INTO restaurants (name, currency)
    DB-->>API: restaurant_id
    API->>DB: INSERT INTO profiles (id=user_id, restaurant_id, role="owner")
    API->>Auth: sign_in_with_password(email, password)
    Note over API: finally: restore_service_role_auth(supabase)
    Auth-->>API: access_token (JWT)
    API-->>UI: 201 { access_token, user, restaurant }
    UI->>UI: Save JWT & tenant in localStorage
    UI->>API: Parallel reload (daily-financials, menu-matrix, menu, orders, simulation)
```

### 28.2 Menu Digitization (OCR / Vision) & Recipe Auto-Costing Workflow

```mermaid
flowchart LR
    Upload["Owner uploads menu screenshot or pastes text"] --> ScanAPI["POST /api/v1/menu/scan"]
    ScanAPI --> Check1{"candidate_items provided?"}
    Check1 -->|Yes| Norm["Normalize items (structured_items)"]
    Check1 -->|No| Check2{"ocr_text provided?"}
    Check2 -->|Yes| Regex["parse_menu_text() regex parser (32% est. cost)"]
    Check2 -->|No| Check3{"image_bytes + GEMINI_API_KEY?"}
    Check3 -->|Yes| Gemini["Gemini 2.0 Flash Vision JSON extraction"]
    Check3 -->|No| Empty["Return 0 items"]
    Empty --> Tess["Browser lazy-loads tesseract.js@5 -> extracts text -> re-calls /scan"]
    Norm & Regex & Gemini & Tess --> Review["Editable Review Table in scan-menu-modal"]
    Review --> Bulk["POST /api/v1/menu/bulk (stamps g.restaurant_id)"]
    Bulk --> DBMenu["INSERT menu_items (packs 'name :: description')"]
    DBMenu --> Recipe["Owner opens Recipe Modal -> POST /api/v1/menu/<id>/recipe"]
    Recipe --> CostCalc["calculate_recipe_cost() -> Replace recipes -> UPDATE menu_items.cost_price"]
    CostCalc --> RefreshMatrix["Reload Menu Table & Kasavana-Smith Matrix"]
```

### 28.3 Money Engine (Daily Financials, Matrix & Simulation) Data Flow

```mermaid
flowchart TD
    DailyForm["Daily Reconciliation Form (dashboard.js)"] -->|POST /api/v1/daily-financials| PrimeCalc["calculate_prime_cost()"]
    PrimeCalc --> InsertDF["INSERT daily_financials (UNIQUE restaurant_id, date)"]
    InsertDF --> GetDF["GET /api/v1/daily-financials (latest + 7-day history)"]
    GetDF --> KPIs["4 KPI Cards + Prime Gauge + 7-Day SVG Chart"]

    InsertDF --> SimAPI["POST /api/v1/simulation/run (SUM last 30 rows)"]
    Sliders["3 What-If Sliders (simulation.js)"] -->|Immediate 1-day preview + 300ms debounced POST| SimAPI
    SimAPI --> SimCalc["simulate_profit_impact()"]
    SimCalc --> SimUI["Hero Margin Delta + Baseline vs Projected Table"]

    MenuItems["menu_items table (active + archived!)"] --> MatrixAPI["GET /api/v1/menu-matrix"]
    SalesLogs["item_sales_logs table (seeded/external only)"] --> MatrixAPI
    MatrixAPI --> MatrixCalc["calculate_menu_matrix() -> Stars / Plowhorses / Puzzles / Dogs"]
    MatrixCalc --> MatrixUI["matrix.js (renders Stars, Plowhorses, Dogs; Puzzles hidden!)"]
```

### 28.4 Customer QR Ordering & Kitchen / Hall LED Lifecycle

```mermaid
sequenceDiagram
    actor Guest
    participant OrderUI as order.html (customer-order.js)
    participant API as backend/routes/orders.py
    participant DB as Supabase Postgres
    participant LedUI as led.html (led.js)
    participant OwnerUI as index.html (orders.js)

    Guest->>OrderUI: Scan Table QR (/order.html?r=UUID&t=5)
    OrderUI->>API: GET /api/v1/public/restaurants/{id}/menu
    API->>DB: SELECT active menu_items (no costs) + payment_details
    API-->>OrderUI: Restaurant + active menu items
    Guest->>OrderUI: Build cart, choose payment (Cash/Card/Wallet/Bank + Ref), submit
    OrderUI->>API: POST /api/v1/public/restaurants/{id}/orders (menu_item_id + qty only)
    API->>DB: Verify active items & recompute prices server-side
    API->>DB: INSERT orders (pack payment into notes) + INSERT order_items
    API-->>OrderUI: 201 Order Receipt + 8-char code

    loop Every 2.5s (while tracking modal open)
        OrderUI->>API: GET /api/v1/public/orders/{order_id}
    end
    loop Every 3s
        LedUI->>API: GET /api/v1/public/restaurants/{id}/led
    end
    loop Every 5s (when tab visible)
        OwnerUI->>API: GET /api/v1/orders?limit=100
    end

    LedUI->>API: PUT /api/v1/orders/{id}/status (accepted -> preparing -> ready -> completed)
    API->>DB: UPDATE orders SET status = ... WHERE id AND restaurant_id
    OrderUI-->>Guest: Play status chime + vibrate + update progress tracker
    Note over DB: Completed orders do NOT insert into item_sales_logs or daily_financials
```

---

## 29. Feature Status Matrix

| Feature | Frontend | Backend | Database | APIs | Status | Evidence |
|---|---|---|---|---|---|---|
| **User Signup & Restaurant Provisioning** | `app.js`, `index.html` (`#auth-modal`) | `routes/auth.py` | `auth.users`, `restaurants`, `profiles` | `POST /api/v1/auth/signup` | **Fully Implemented** *(lacks rate limit & email confirm)* | `backend/routes/auth.py#L17-L143`, `frontend/js/app.js#L299-L340` |
| **User Login & Session Verification** | `app.js`, `led.js`, `api.js` | `routes/auth.py`, `middleware/auth.py` | `auth.users`, `profiles`, `restaurants` | `POST /api/v1/auth/login`, `GET /api/v1/auth/me` | **Partially Implemented** *(compromised by hardcoded auto-login & no token refresh/logout API)* | `frontend/js/app.js#L28-L87`, `frontend/js/led.js#L24-L107` |
| **Password Reset / OAuth / MFA** | None | None | Supabase built-in (unwired) | None | **Not Found** | No routes or UI elements |
| **Role-Based Access Control (RBAC)** | None | `g.role` set only (`middleware/auth.py#L99`) | `profiles.role` CHECK + 1 RLS policy | None enforced | **Backend Only / Partial** *(not enforced by API)* | `backend/middleware/auth.py#L99`, zero role checks in `backend/routes/` |
| **Multi-Restaurant / Multi-Branch Switching** | Static pill opens auth modal | 1:1 `profiles.restaurant_id` | No `memberships` join table | None | **Not Found** | `database/migrations/001_core_schema.sql#L29-L35` |
| **Daily Financial Logging & Prime Cost KPIs** | `dashboard.js`, `index.html` Tab 1 | `routes/engine.py`, `money_engine.py` | `daily_financials` | `GET/POST /api/v1/daily-financials` | **Partially Broken** *(re-logging same date returns HTTP 500 `UNIQUE` violation)* | `backend/routes/engine.py#L127`, `database/schema.sql#L105` |
| **7-Day Gross Sales Trend Chart** | `dashboard.js#L132-L358` | `routes/engine.py#L28-L35` | `daily_financials` | `GET /api/v1/daily-financials` | **Fully Implemented** | `frontend/js/dashboard.js#L132-L358` |
| **Kasavana-Smith Menu Engineering Matrix** | `matrix.js`, `index.html` Tab 2 | `routes/engine.py`, `money_engine.py` | `menu_items`, `item_sales_logs` | `GET /api/v1/menu-matrix` | **Broken / Potentially Broken** *(Puzzles hidden from DOM yet counted; 0-volume misclassifies all as high-volume; includes archived items; no sales-log UI)* | `frontend/index.html#L294-L334`, `frontend/js/matrix.js#L102-L145`, `backend/services/money_engine.py#L108-L128` |
| **Menu Catalog CRUD** | `menu.js`, `index.html` Tab 3 | `routes/menu.py` | `menu_items` | `GET/POST/PUT/DELETE /api/v1/menu/*` | **Partially Broken** *(`PUT` with description-only throws `NameError`)* | `backend/routes/menu.py#L327` |
| **Menu Screenshot / OCR Scanner & Bulk Import** | `menu.js#L316-L549`, Tesseract.js fallback | `routes/menu.py`, `services/menu_scanner.py` | `menu_items` | `POST /api/v1/menu/scan`, `POST /api/v1/menu/bulk` | **Fully Implemented** *(Gemini Vision env-gated & unverified in prod; no upload size limit)* | `backend/services/menu_scanner.py`, `tests/test_menu_scan.py` |
| **Recipe BOM & Auto Plate Costing** | `menu.js#L554-L684` | `routes/menu.py`, `money_engine.py` | `recipes`, `menu_items` | `GET/POST /api/v1/menu/<id>/recipe` | **Fully Implemented** *(minor UI state-loss bug on row deletion)* | `backend/routes/menu.py#L410-L537`, `frontend/js/menu.js#L575-L607` |
| **What-If Profit Simulation** | `simulation.js`, `index.html` Tab 4 | `routes/simulation.py`, `money_engine.py` | `daily_financials` | `POST /api/v1/simulation/run` | **Partially Implemented** *(1-day local preview vs 30-day backend baseline jump; zero elasticity)* | `frontend/js/simulation.js#L84-L154`, `backend/routes/simulation.py#L58-L85` |
| **QR Code Generator (Single & Bulk 1–200 Tables)** | `orders.js#L276-L483`, `vendor/qrcode.min.js` | N/A (client-side) | N/A | N/A | **Fully Implemented** | `frontend/js/orders.js#L276-L483` |
| **Guest QR Ordering & Server-Side Pricing** | `order.html`, `customer-order.js` | `routes/orders.py` | `restaurants`, `menu_items`, `orders`, `order_items` | `GET /api/v1/public/restaurants/<id>/menu`, `POST .../orders` | **Fully Implemented** *(no size/modifier picker; no tax/delivery fee)* | `backend/routes/orders.py#L185-L393`, `tests/test_orders.py` |
| **Guest Live Order Tracking & Chimes** | `order.html`, `customer-order.js#L356-L618` | `routes/orders.py` | `orders`, `order_items` | `GET /api/v1/public/orders/<id>` | **Partially Broken** *(closing tracking modal stops polling for sticky active-order bar)* | `frontend/js/customer-order.js#L687-L693` |
| **Owner Live Orders Feed & Status Workflow** | `index.html` Tab 5, `orders.js` | `routes/orders.py` | `orders`, `order_items` | `GET /api/v1/orders`, `PUT /api/v1/orders/<id>/status` | **Partially Broken** *(5s poll overwrites payment form; completed orders don't sync to sales/financials)* | `frontend/js/orders.js#L63-L69,L146` |
| **Manual Bank & Wallet Payment Settings** | `index.html` Tab 5, `orders.js`, `customer-order.js` | `routes/orders.py` | `restaurants.payment_details` (mig 005) | `GET/PUT /api/v1/orders/payment-settings` | **Partially Broken** *(5s polling wipes form edits; mig 005 missing from `schema.sql`)* | `frontend/js/orders.js#L65,L146`, `database/migrations/005_payment_details.sql` |
| **Live Kitchen / Hall LED Display (KDS)** | `led.html`, `led.js` | `routes/orders.py` | `orders`, `order_items` | `GET /api/v1/public/restaurants/<id>/led`, `PUT /api/v1/orders/<id>/status` | **Partially Broken / Insecure** *(hardcoded owner auto-login; JWT in URL query param; `initialMode` unused)* | `frontend/js/led.js#L8-L25,L83-L107`, `frontend/js/orders.js#L399` |
| **Legal Modals (Privacy Policy & Terms)** | `index.html#L796-L848`, `app.js#L166-L181` | None | None | None | **UI Only** | Static `<dialog>` modals |
| **Financial Benchmarks Footer** | `index.html#L186-L246` | None | None | None | **UI Only** | Static educational cards |
| **Inventory / Stock / Waste / Suppliers / Purchasing** | None | None | None | None | **Not Found** | No files, tables, or routes |
| **Staff Management / Scheduling / Payroll** | None | None | `profiles.role` only | None | **Not Found** | No files or routes |
| **CRM / Customers / Loyalty / Marketing / Reviews** | None | None | None | None | **Not Found** | Customer name/phone stored per-order only (`orders`) |
| **Subscriptions / Billing / Online Payments (Stripe)** | None | None | None | None | **Not Found** | No files, tables, SDKs, or routes |
| **Super-Admin Control Plane** | None | None | None | None | **Not Found** | No files or routes |

---

## 30. Bugs & Potential Issues

| ID | Severity | Category | File Path & Lines | Evidence & Impact | Recommended Solution |
|---|---|---|---|---|---|
| **BUG-01** | **CRITICAL** | Backend Crash (`NameError`) | `backend/routes/menu.py#L316-L328` | Line 327 invokes `_unpack_name_and_description(...)`, which is **never defined** in `menu.py`. Any `PUT /api/v1/menu/<item_id>` updating `description` without `name` throws an unhandled `NameError` (HTTP 500). | Define `_unpack_name_and_description(raw_name)` (mirroring `_split_name` in `orders.py`), or better yet, add a dedicated `description TEXT` column to `menu_items`. |
| **BUG-02** | **HIGH** | Frontend UX / Data-Loss Bug | `frontend/js/orders.js#L63-L69,L146` | `loadOrders()` calls `this.startPolling()` on every successful 5-second poll, which calls `this.loadPaymentSettings()`, issuing an extra `GET /api/v1/orders/payment-settings` every 5 seconds and **overwriting whatever the owner is actively typing in the Bank & Wallet Payment Details form**! | Call `loadPaymentSettings()` once on session init (or tab open) instead of inside `startPolling()`, and only start the polling interval if `this.state.timer` is `null`. |
| **BUG-03** | **HIGH** | Backend / DB Constraint Crash | `backend/routes/engine.py#L127`, `database/schema.sql#L105` | `daily_financials` enforces `UNIQUE(restaurant_id, date)`, while `save_daily_financials()` uses `.insert(record)`. Logging financials twice for the same service date (e.g., to correct a typo) triggers a Postgres unique constraint error and returns HTTP 500 `DATABASE_ERROR`. | Use `.upsert(record, on_conflict="restaurant_id,date")` or handle duplicate-key errors cleanly with a `409` or update workflow. |
| **BUG-04** | **HIGH** | Menu Matrix UI Data Loss | `frontend/index.html#L294-L334`, `frontend/js/matrix.js#L102-L145` | The `Puzzles` quadrant HTML (`#quadrant-puzzles-list`) was removed from `index.html`, yet `matrix.js` still adds `quadrants.puzzles.length` into `allItemsCount` (`#matrix-total-items`, `#qtab-count-all`). Every high-margin/low-volume dish vanishes from the UI while inflating the total count. | Either restore the 4th quadrant (e.g., "💎 High-Margin Picks") or reassign/display those items explicitly in the UI so no menu items disappear silently. |
| **BUG-05** | **HIGH** | Disconnected Financial & Ordering Data Pipeline | `backend/routes/orders.py#L577-L607`, `backend/routes/engine.py#L143-L196` | Completing QR orders (`status = "completed"`) never writes to `item_sales_logs` or aggregates into `daily_financials`, and there is no API/UI to manually enter `item_sales_logs`. Consequently, every real restaurant's Matrix has `volume = 0` for all items! | On order completion (idempotently, preventing double-counting on status toggles), record `order_items` into `item_sales_logs` and expose an optional daily revenue auto-fill helper from completed orders. |
| **BUG-06** | **MEDIUM** | Financial Math Edge Case (Zero-Volume Matrix) | `backend/services/money_engine.py#L103-L110` | When `total_volume == 0`, `popularity_threshold == 0.0`, and `item["volume"] >= 0.0` evaluates `True` for every dish. All zero-sales items are classified as `Stars` or `Plowhorses` (High Popularity) instead of an explicit `UNRATED` / `NO_SALES` state. | Require `total_volume > 0` before classifying popularity, or return a distinct `insufficient_sales_data` flag/state. |
| **BUG-07** | **MEDIUM** | Matrix Includes Archived Menu Items | `backend/routes/engine.py#L154-L159` | `get_menu_matrix` queries `menu_items` without `.eq("is_active", True)`, allowing soft-deleted dishes to skew ACM and Popularity Threshold. | Add `.eq("is_active", True)` to the `menu_items` query in `get_menu_matrix()`. |
| **BUG-08** | **MEDIUM** | Simulation Baseline Jump (1-Day vs 30-Day) | `frontend/js/simulation.js#L84-L154`, `backend/routes/simulation.py#L58-L85` | Local slider preview computes from 1-day `dashboard.state.financials`, then 300ms later `/api/v1/simulation/run` returns the unscaled sum of up to 30 `daily_financials` rows while labeling it "Monthly". | Cache the last backend `baseline` inside `simulation.state` for `computeLocalPreview()`, and display the exact day count (`Based on last N recorded days`) or normalize to 30 days explicitly. |
| **BUG-09** | **MEDIUM** | Schema Consolidation Drift | `database/schema.sql`, `database/migrations/005_payment_details.sql` | `database/schema.sql` omits `005_payment_details.sql` (`restaurants.payment_details JSONB`). Fresh deployments using `schema.sql` fail `PUT /api/v1/orders/payment-settings` with `503 MIGRATION_REQUIRED`. | Append `005_payment_details.sql` into `database/schema.sql` and add it to `test_migrations.py`. |
| **BUG-10** | **MEDIUM** | Customer Active Order Bar Stops Updating | `frontend/js/customer-order.js#L687-L693` | Closing `#co-success-modal` ("Back to Menu") triggers the `close` listener which clears `state.trackTimer`, freezing `#co-active-order-bar` status and preventing status chimes while browsing. | Keep `state.trackTimer` running while `LAST_ORDER_KEY` is active and not in `FINAL_STATUSES`; only stop `clockTimer` when the modal is closed. |
| **BUG-11** | **MEDIUM** | Recipe Modal Loses Unsaved Row Edits on Delete/Add | `frontend/js/menu.js#L575-L620` | Editing ingredient name/qty/unit/cost inputs in `#recipe-modal` updates DOM inputs only—not `this.state.recipeIngredients`. Clicking `+ Add Ingredient Row` or `✕` calls `renderRecipeRows()` from stale `state.recipeIngredients`, wiping unsaved typing in all other rows! | Sync all 4 input fields (`ing-name`, `ing-qty`, `ing-unit`, `ing-cost`) into `this.state.recipeIngredients[index]` on `input` events. |
| **BUG-12** | **LOW** | Negative Margin Formatting (`+-Rs. X`) | `frontend/js/menu.js#L184,L641`, `frontend/js/matrix.js#L197` | Templates unconditionally prepend `+` before `${formatCurrency(margin)}`, producing `+-Rs. 50` or `+-$5.00` on loss-making dishes. | Render `${margin >= 0 ? "+" : ""}${formatCurrency(margin)}` and style negative margins in `text-rose`. |
| **BUG-13** | **LOW** | Unused / Miswired UI & Query Parameters | `frontend/js/led.js#L8`, `frontend/js/dashboard.js#L87,L101`, `frontend/index.html#L123,L891` | `led.js` parses `initialMode` (`?mode=kitchen`) but never uses it; `dashboard.js` looks up missing `#prime-gauge-pointer` and styles `NO_DATA` as red `status-alert`; `index.html` hardcodes initial gauge width `59%` and a fixed Pizza Club UUID in the footer KDS link. | Wire `initialMode`, add neutral styling for `NO_DATA`, set initial gauge width to `0%`, and populate the footer KDS link dynamically from `api.getRestaurant()?.id`. |
| **BUG-14** | **LOW** | Undeclared Direct Python Dependencies & Unused `psycopg2` | `requirements.txt`, `backend/requirements.txt`, `backend/services/supabase_client.py`, `menu_scanner.py`, `errors.py` | `PyJWT` and `httpx` are imported directly without being declared in `requirements.txt`; `psycopg2-binary` is declared and installed but never imported. | Explicitly pin `httpx` and `PyJWT` in `requirements.txt` and remove unused `psycopg2-binary` (unless direct SQL migrations are added). |
| **BUG-15** | **LOW** | Duplicate CSS Rules & Overridden `.navbar-logo` | `frontend/css/style.css#L75-L100,L528-L540`, `frontend/css/order.css#L21-L39` | `.matrix-stats-bar` is declared twice consecutively in `style.css`; `.navbar-logo` is redefined in `order.css`, overriding `style.css` on all pages. | Deduplicate `.matrix-stats-bar` and keep `.navbar-logo` defined in a single place (`style.css`). |
| **BUG-16** | **LOW** | Order Status State Machine Unvalidated & Permanent Menu Delete | `backend/routes/orders.py#L577-L607`, `frontend/js/menu.js#L303` | `PUT /api/v1/orders/<id>/status` allows arbitrary transitions (e.g., `cancelled -> completed`). `menu.js` passes `?permanent=true`, permanently deleting menu items (and cascading their `item_sales_logs` and `recipes`!) instead of soft-archiving. | Enforce valid order transition rules server-side; default UI delete to soft-archive (`is_active=false`) with an explicit archive view/restore option. |

*(Security-specific bugs **SEC-01** through **SEC-14** are detailed separately in Section 23.)*

---

## 31. Missing Features

For a production multi-tenant Restaurant SaaS platform, the following capabilities are completely absent:

1. **Commercial SaaS Infrastructure:** Subscription plans, Stripe/payment gateway billing, trials, quotas/entitlements, invoicing, and super-admin tenant management.
2. **Identity & Team Lifecycle:** Password reset/forgot-password flow, email verification enforcement, JWT refresh token handling, server-side logout/revocation, team/staff invite workflow, RBAC route guards, and multi-branch/multi-restaurant account switching (`restaurant_memberships`).
3. **Closed-Loop POS / Order-to-Finance Sync:** Automatic flow of completed QR orders into `item_sales_logs` and daily revenue summaries; POS integrations (Square, Toast, Clover, Foodpanda/delivery aggregators).
4. **Menu Modifiers, Variants & Pricing Rules:** Size selection (`Small/Medium/Large/Family`) and add-on toppings/modifiers on `order.html`, tax/GST calculation, service charges, discounts/promo codes, and delivery fee support.
5. **Inventory, Stock & Waste Management:** Centralized ingredient master catalog (so updating cheese price once recalculates all pizza recipes), stock levels, purchase orders, supplier directory, and food waste logging.
6. **Customer CRM & Retention:** Unified customer profiles, order history, loyalty points, SMS/WhatsApp order notifications, marketing campaigns, and review tracking.
7. **Reporting & Exports:** CSV/Excel/PDF financial reports, date-range filtering (>7 days), profit-and-loss (P&L) including fixed operating expenses, and automated daily/weekly owner digest emails.
8. **White-Label Tenant Branding:** Database-stored tenant logo, tagline, address, theme accent, and dynamic currency selector during signup/settings (replacing hardcoded Pizza Club Sargodha UI text).

---

## 32. Technical Limitations

1. **Service-Role Key Bypasses PostgreSQL RLS:** Because the Flask backend uses `SUPABASE_SERVICE_ROLE_KEY`, database RLS does not act as a second line of defense against bugs in Flask route filters.
2. **Column Packing Workarounds:** Storing `description` inside `menu_items.name` (`"Name :: Desc"[:255]`) and `payment_method` + `payment_ref` inside `orders.notes` (`"[Pay:method|Ref:ref] notes"[:500]`) causes silent string truncation and brittle string parsing instead of proper relational columns.
3. **HTTP Polling Architecture on Serverless:** Polling every 2.5s–5s across guests, owners, and KDS screens scales poorly in serverless invocation costs and latency compared to Supabase Realtime / WebSockets / SSE.
4. **No Automated DB Migration Tooling:** Manual SQL execution in Supabase SQL Editor is error-prone (evidenced by `schema.sql` drifting behind `005_payment_details.sql` and `orders.py` needing runtime `42703` error detection for missing columns).
5. **No Build / Asset Optimization Pipeline:** Serving raw `705 KB` PNG and `941 KB` base64-embedded SVG favicons/logos and unminified JS/CSS hurts mobile QR menu load speed.
6. **Zero-State Coupling to Single Tenant:** Current frontend branding, credentials, and footer KDS links are hardwired to Pizza Club Sargodha, preventing self-serve multi-tenant onboarding without code edits.

---

## 33. Verified vs Unverified Information

### 33.1 Directly Verified (100% Evidence-Backed)
- Every source file in `api/`, `backend/`, `database/`, `frontend/`, `tests/`, and root config files (`vercel.json`, `render.yaml`, `Procfile`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`).
- Complete 26-route API surface, validation rules, error codes, and exact Python math formulas in `money_engine.py` and `menu_scanner.py`.
- All 8 PostgreSQL table definitions, triggers, indexes, constraints, and RLS policies in `database/schema.sql` and `database/migrations/001..005*.sql`.
- Execution of the full Python test suite (`106 / 106` passing in `2.779s` under Python `3.14.7`) and Node.js JS syntax validation (`9 / 9` passing).
- Git commit history (`git log -n 15`) and installed `.venv` packages (`pip list`).

### 33.2 Cannot Be Verified Under Strict Read-Only Audit Constraints
1. **Live Supabase Database State:** Cannot verify which migrations (especially `004_customer_orders.sql` and `005_payment_details.sql`) are actually applied in production Supabase, nor live row counts, active users, or live RLS behavior against real PostgreSQL.
2. **Actual Environment Variable Values (`.env`, `.env.local`, Vercel Dashboard, Render Dashboard):** Intentionally not read to adhere strictly to secret-protection rules. Cannot verify whether `GEMINI_API_KEY`, `CORS_ORIGINS`, `FLASK_ENV=production`, or strong `SECRET_KEY` are configured in live production.
3. **Live Production Deployment Health & Plan Tiers:** Cannot verify whether Render is still active alongside Vercel, Vercel function timeout tier (Hobby 10s vs Pro 60s), or live traffic/error logs.
4. **Live Gemini Vision Extraction Quality & Costs:** Cannot verify actual Gemini 2.0 Flash response accuracy, latency, or billing quota without making live paid API calls.
5. **Cross-Browser / Mobile Visual Rendering:** No headless browser or Playwright execution was performed during this read-only static audit.

---

## 34. Final Technical Summary

**Restaurant Money Engine** has a well-structured, clean MVP core: a modular Flask API factory with strict input validation, fail-closed tenant authentication, server-side QR order pricing, a pure-Python financial calculation engine, an OCR/Vision menu digitizer, and a responsive zero-build frontend serving three distinct personas (Owner Cockpit, Dining Guest QR Menu, and Kitchen/Hall LED Display), backed by 106 passing unit/integration tests.

However, **before operating as a secure, multi-tenant production SaaS**, five immediate P0 priorities must be resolved:
1. **Eliminate Credential Exposure (`SEC-01`, `SEC-03`):** Rotate the exposed owner password, remove all hardcoded credentials and auto-login hooks from `app.js`, `led.js`, and `led.html`, and stop passing JWTs in URL query parameters (`orders.js#L399`).
2. **Harden Multi-Tenant Security (`SEC-02`, `SEC-04`, `SEC-05`, `SEC-06`):** Lock down `profiles` RLS `INSERT`/`UPDATE` policies, fix the singleton `supabase` client auth-mutation race condition, enforce `@require_roles` RBAC, and sanitize `showToast()` against XSS.
3. **Fix High-Impact Functional Bugs (`BUG-01` to `BUG-05`):** Fix the `_unpack_name_and_description` `NameError` in `menu.py`, stop `orders.js` from overwriting the payment form every 5 seconds, switch `POST /api/v1/daily-financials` to upsert, reconcile the hidden `Puzzles` quadrant in `matrix.js`/`index.html`, and connect completed QR orders to `item_sales_logs`.
4. **Complete Multi-Tenant Decoupling:** Replace hardcoded Pizza Club Sargodha text, UUIDs, and default `PKR` currency with database-driven restaurant settings, and add `005_payment_details.sql` to `database/schema.sql`.
5. **Optimize Performance & Commercial Readiness:** Compress the `705 KB` PNG / `941 KB` SVG assets, replace aggressive HTTP polling with Supabase Realtime or longer/event-driven updates, add date-bounded SQL aggregation for `item_sales_logs`, and layer on subscription billing, team management, and automated CI/CD testing.

---

## 35. Actionable Audit & Improvement Plan (Supabase, Navbar, Responsive Design & Pizza Club Footer)

> **Status:** **Implemented & Verified (see Section 36 for actual test results and items pending live browser / Supabase SQL Editor confirmation).** This section documents the audit findings and implementation specifications for: (1) Supabase Integration, (2) Complete Navbar Audit & Redesign, (3) Full Responsive Design (`320px`–`1920px`), and (4) Pizza Club Sargodha Restaurant Footer.

---

### 35.1 Existing Supabase Architecture & End-to-End CRUD Audit

#### Architecture & Communication Flow
```text
Browser (Vanilla ES6 Modules)
  └── fetch() + Authorization: Bearer <Supabase Access JWT>
        └── Flask WSGI API (Vercel /api/index.py -> backend/app.py)
              ├── @require_auth (backend/middleware/auth.py)
              │     ├── 1. supabase.auth.get_user(token)     --> Supabase GoTrue Auth (HTTPS)
              │     └── 2. SELECT restaurant_id, role        --> Supabase PostgREST (profiles)
              ├── current_restaurant_id() (backend/middleware/tenant.py)
              └── Route Queries (backend/routes/*.py)
                    └── Singleton supabase Client (SUPABASE_SERVICE_ROLE_KEY) --> Supabase PostgREST (PostgreSQL 14+)
```

- **Key Architectural Fact:** The frontend **never** connects directly to Supabase; all Auth and DB operations are proxied through Flask using the singleton `supabase==2.13.0` Python client (`backend/services/supabase_client.py`) configured with `SUPABASE_SERVICE_ROLE_KEY` (with adapter support for both legacy JWT keys and opaque `sb_secret_*` / `sb_publishable_*` keys).
- **Important Implication:** Because the backend uses the service-role key, **PostgreSQL Row Level Security (RLS) is bypassed for all Flask API queries**. Runtime tenant isolation depends 100% on backend `.eq("restaurant_id", current_restaurant_id())` filters, while DB-level RLS (`003_row_level_security.sql` + `004_customer_orders.sql`) acts only as a guard against direct client-to-Supabase PostgREST access.

#### End-to-End Feature CRUD Verification Matrix

| Feature / Domain | DB Table(s) | Create (Save) | Read (Retrieve) | Update | Delete | Actual Verified Status |
|---|---|---|---|---|---|---|
| **Auth / Tenant Onboarding** | `auth.users`, `restaurants`, `profiles` | `POST /api/v1/auth/signup` (works + rollback) | `POST /login`, `GET /me` (works) | **Missing** (no restaurant/profile update API) | **Missing** (no account/logout revocation API) | Partially working; compromised by hardcoded auto-login (`app.js`, `led.js`, `led.html`) and singleton auth race condition. |
| **Daily Financials & Prime Cost** | `daily_financials` | `POST /api/v1/daily-financials` (**BUG:** `.insert()` fails HTTP 500 on duplicate date) | `GET /api/v1/daily-financials` (latest + 7 rows) | **Broken/Missing** (cannot update same day) | **Missing** | Read works; Create fails on same-day re-entry due to `UNIQUE(restaurant_id, date)`. |
| **Menu Catalog** | `menu_items` | `POST /api/v1/menu/`, `POST /api/v1/menu/bulk` (works) | `GET /api/v1/menu/` (works) | `PUT /api/v1/menu/<id>` (**BUG:** crashes `NameError` if only `description` sent) | `DELETE /api/v1/menu/<id>` (soft archive or `?permanent=true`) | Works for full-form UI edits; description-only API update crashes (`menu.py#L327`); UI hard-deletes (`?permanent=true`). |
| **Recipe BOM Costing** | `recipes`, `menu_items` | `POST /api/v1/menu/<id>/recipe` (insert-before-delete + rollback + updates `menu_items.cost_price`) | `GET /api/v1/menu/<id>/recipe` (ownership checked first) | Replace-all via `POST` | Replace with `[]` via `POST` | Solid backend ownership & rollback; minor UI bug loses unsaved edits when deleting/adding rows (`menu.js#L575-L620`). |
| **Menu Matrix (Kasavana-Smith)** | `menu_items`, `item_sales_logs` | **Disconnected** (no API/UI inserts into `item_sales_logs`!) | `GET /api/v1/menu-matrix` (includes archived items!) | N/A | N/A | **Disconnected from live orders** — `item_sales_logs` stays empty unless seeded; 0-volume misclassifies all dishes as high-popularity; Puzzles hidden in DOM. |
| **Profit Simulation** | `daily_financials` | N/A (ephemeral compute) | `POST /api/v1/simulation/run` (reads last 30 rows) | N/A | N/A | Works server-side; local slider preview uses 1-day state while server sums up to 30 days. |
| **Guest QR Ordering** | `restaurants`, `menu_items`, `orders`, `order_items` | `POST /api/v1/public/restaurants/<id>/orders` (server-priced + header rollback) | `GET /public/restaurants/<id>/menu`, `GET /public/orders/<id>` | N/A (public cannot mutate) | N/A | Fully functional end-to-end; completed orders do not sync to `item_sales_logs`. |
| **Owner Orders & KDS LED** | `orders`, `order_items` | Via public QR order | `GET /api/v1/orders`, `GET /public/restaurants/<id>/led` | `PUT /api/v1/orders/<id>/status` (no state-machine validation) | **Missing** (no delete endpoint; cancel via status) | Functional; owner 5s poll re-fetches payment settings and wipes unsaved typing (`orders.js#L146`). |
| **Bank & Wallet Payment Details** | `restaurants.payment_details` *(mig 005)* | Via `PUT` | `GET /api/v1/orders/payment-settings` & `GET /public/.../menu` | `PUT /api/v1/orders/payment-settings` | Clear fields via `PUT` | Works if migration `005` was run; `schema.sql` omits migration `005`; 5s poll bug wipes unsaved form edits. |

---

### 35.2 Database Tables & Relationships Summary

Complete schema details and the Mermaid ER diagram are documented in **Section 13**. Key structural summary for the improvement plan:
- **8 Public Tables:** `restaurants` (root tenant) -> `profiles` (1:1 `auth.users`, single `restaurant_id`, `role`), `menu_items` (dual synced columns `selling_price/price`, `cost_price/cost`, descriptions packed into `name`), `recipes` (FK `menu_item_id`, no `restaurant_id`), `daily_financials` (`UNIQUE(restaurant_id, date)`), `item_sales_logs` (FK `restaurant_id`, `item_id`), `orders` (payment method & ref packed into `notes`), `order_items` (FK `order_id`, `restaurant_id`, `menu_item_id SET NULL`).
- **Schema Drift & Integrity Notes:**
  - `database/schema.sql` includes migrations `001`–`004` but omits `005_payment_details.sql`.
  - `profiles` RLS (`003_row_level_security.sql#L59-L68`) permits self-`INSERT` and self-`UPDATE` without locking `restaurant_id` or `role`.
  - `restaurants`, `profiles`, and `daily_financials` have `updated_at` columns without `BEFORE UPDATE` triggers.

---

### 35.3 Current Supabase & Integration Problems (Prioritized)

1. **[CRITICAL — Security] Hardcoded Owner Credentials & Silent Auto-Login:** `frontend/js/app.js#L28-L58`, `frontend/js/led.js#L24-L107`, `frontend/led.html#L72,L77` expose owner credentials and auto-sign in any visitor.
2. **[CRITICAL — Security] `profiles` RLS Privilege Escalation:** Authenticated direct PostgREST callers could mutate `profiles.restaurant_id` or `profiles.role` (`003_row_level_security.sql#L59-L68`).
3. **[CRITICAL — Crash] Undefined Helper on Partial Menu Update:** `backend/routes/menu.py#L327` calls undefined `_unpack_name_and_description()` when `PUT` updates `description` without `name`.
4. **[HIGH — Security] JWT Passed in URL Query String:** `frontend/js/orders.js#L399` appends `&token=<JWT>` when opening `led.html`, and `led.js` never strips it from the URL.
5. **[HIGH — Concurrency] Shared Singleton Supabase Auth Mutation:** `backend/routes/auth.py` mutates the global `supabase` client during `sign_in_with_password()` and restores service-role headers in `finally:`, risking cross-request auth corruption under multi-threaded WSGI workers.
6. **[HIGH — Data/UX] Same-Day Daily Financials Insert Failure:** `POST /api/v1/daily-financials` uses `.insert()` instead of `.upsert()`, throwing HTTP 500 on duplicate `(restaurant_id, date)`.
7. **[HIGH — Data/UX] 5-Second Order Poll Overwrites Payment Settings Form:** `frontend/js/orders.js#L146` invokes `startPolling()` -> `loadPaymentSettings()` on every 5s tick, wiping unsaved bank/wallet inputs.
8. **[HIGH — Disconnected Data] Orders -> Sales Logs Disconnect & Zero-Volume Matrix:** Completed orders never record rows in `item_sales_logs`, leaving Matrix volumes at `0` (where `0 >= 0.0` misclassifies every dish as high-popularity) and `get_menu_matrix` includes archived items (`is_active = false`).
9. **[HIGH — AuthZ] Unenforced RBAC:** `g.role` is loaded by `@require_auth` (`middleware/auth.py#L99`) but never checked on any route.
10. **[MEDIUM — Schema/Frontend] Miscellaneous Sync Gaps:** `schema.sql` missing migration `005`; `Puzzles` quadrant hidden in `index.html` yet counted in `matrix.js` totals; `simulation.js` 1-day local preview vs 30-day backend jump; `customer-order.js` stops active-order polling when confirmation modal closes.

---

### 35.4 Complete Navbar & Navigation Button Inventory (All 3 Pages)

Every header, navbar, sticky bar, and footer navigation control across all 3 HTML entry points has been inspected against its JS handler:

#### A. Owner Dashboard (`frontend/index.html`)

| Location | Element ID / Selector | Current Label | Actual Purpose & Handler | Works? | Issues Found |
|---|---|---|---|---|---|
| Top Header | `.brand-section` (`L30-36`) | Logo + `Pizza Club` / `Taste Never Before...` | Static non-interactive div | N/A | Should navigate/reset to Financial Health overview on click. |
| Top Header | `#btn-open-branch-modal` (`L40`) | `Pizza Club Sargodha (PKR)` | Opens `#auth-modal` (`app.js#L272-277`) | Misleading | **Duplicate of `#btn-open-auth-modal`**! Title says `"Click to view restaurant details"` & ID implies branch switcher, but opens Login/Signup modal. |
| Top Header | `#btn-open-auth-modal` (`L44`) | `Account` / `Sign In` | Opens `#auth-modal` (`app.js#L279-287`) | Yes | Redundant alongside `#btn-open-branch-modal`; does not display active user role/email cleanly. |
| Top Header | `#btn-refresh-health` (`L47`) | `API Online` | Calls `check()` (`GET /health`) (`app.js#L208-215`) | **Buggy** | Always shows `"API connection verified!"` toast even when `/health` fails and sets `"Backend Offline"`! |
| Primary Nav | `.nav-tab-btn[data-tab="tab-overview"]` (`L59`) | `📊 Financial Health` | Activates Tab 1 (`app.js#L137-150`) | Yes | No mobile hamburger drawer; relies on clipped horizontal scroll on narrow screens. |
| Primary Nav | `.nav-tab-btn[data-tab="tab-matrix"]` (`L60`) | `⭐ Menu Matrix (Kasavana-Smith)` | Activates Tab 2 | Yes | Label overly long on mobile/tablet; jargon `"Kasavana-Smith"` already appears in panel title. |
| Primary Nav | `.nav-tab-btn[data-tab="tab-recipes"]` (`L61`) | `🍽️ Recipe & Plate Costing` | Activates Tab 3 | Yes | Unclear that this tab also houses Menu Catalog CRUD & Menu Screenshot Scanner. Better: `Menu & Recipes`. |
| Primary Nav | `.nav-tab-btn[data-tab="tab-simulation"]` (`L62`) | `🔮 Profit Simulation Engine` | Activates Tab 4 | Yes | Slightly verbose; cleaner as `Profit Simulator`. |
| Primary Nav | `.nav-tab-btn[data-tab="tab-orders"]` (`L63`) | `🧾 Orders & QR Menu` | Activates Tab 5 | Yes | Missing live pending-order badge count in navbar tab for instant awareness from other tabs. |
| Footer Nav | `.footer-tab-link[data-go-tab]` (5 links, `L869-873`) | 5 Module Links | Triggers corresponding `.nav-tab-btn.click()` + smooth scroll (`app.js#L153-163`) | Yes | Consistent after label alignment. |
| Footer Status | `.footer-kds-link` (`L891`) | `Open Live LED Screen ↗` | Opens `led.html?r=f09f02fd-...` | **Broken for multi-tenant** | Hardcoded static Pizza Club Sargodha UUID instead of active `api.getRestaurant()?.id`! |
| Footer Legal | `#link-privacy-policy` (`L901`), `#link-terms-of-service` (`L903`) | `Privacy Policy` \| `Terms of Service` | Opens `#modal-privacy-policy` / `#modal-terms-of-service` (`app.js#L169-181`) | Yes | Keep intact inside redesigned footer. |

#### B. Guest QR Ordering Page (`frontend/order.html`)

| Location | Element ID / Selector | Current Label | Actual Purpose & Handler | Works? | Issues Found |
|---|---|---|---|---|---|
| Sticky Header | `.co-header-main` (`L28-35`) | Logo + `#co-restaurant-name` | Displays restaurant identity | Yes | Hardcoded Pizza Club fallback text; no quick jump-to-top click. |
| Sticky Header | `#co-table-badge` (`L36`) | `Table X` | Displays QR table number | Yes | Clean informational badge. |
| Sticky Header | `#co-search` (`L38`) | `🔍 Search menu…` | Multi-term dish filter (`customer-order.js#L645-652`) | Yes | Works well. |
| Sticky Header | `#co-categories` (`.co-chip`, `L39`) | `All`, category chips | Filters menu by category + scrolls to top | Yes | Works well; add visible touch padding (`min-height: 40px–44px`). |
| Sticky Order Bar | `#co-view-active-order` (`L49`) | `Track Order →` | Re-opens `#co-success-modal` (`customer-order.js#L656-665`) | **Partially Buggy** | Polling stops when modal is closed (`L687-693`), so status pill in bar freezes until clicked. Sticky `top: 98px` (`order.css#L394`) misaligns when header height varies! |
| Bottom Sticky Bar | `#co-cart-bar` (`L58`) | `X items · View Cart` | Opens `#co-cart-modal` (`customer-order.js#L641`) | Yes | Works well; needs safe-area bottom inset (`env(safe-area-inset-bottom)`) on notched iOS/Android phones. |
| Page Footer | *(None)* | *(Missing)* | — | **Missing** | Guests have no address, Google Maps directions, clickable phone numbers, or Facebook link on `order.html`. |

#### C. Live Kitchen / Hall LED Display (`frontend/led.html`)

| Location | Element ID / Selector | Current Label | Actual Purpose & Handler | Works? | Issues Found |
|---|---|---|---|---|---|
| LED Header | `#led-clock` (`L29`) | `--:--:--` | Live local clock (`led.js#L337-340`) | Yes | Works well. |
| LED Header | `#led-kitchen-auth-btn` (`L30`) | `👨‍🍳 Kitchen Access` / `Kitchen Active` / `Kitchen Sign In` | Signs out immediately when active, or opens `#led-auth-modal` (`led.js#L369-379`) | **UX/Security Issue** | Signs out with zero confirmation when clicked; auto-login contradicts sign-out on reload; label `"Kitchen Active"` doesn't indicate clicking it signs out. |
| LED Header | `#led-mode-btn` (`L31`) | `Mode: Kitchen (Items)` / `Mode: Hall LED (Table Only)` | Toggles item details (`led.js#L350-354`) | **Partially Buggy** | `initialMode` (`?mode=kitchen` / `?mode=hall`) is read on `led.js#L8` but never applied on startup! |
| LED Header | `#led-sound-btn` (`L32`) | `🔔 Sound: ON` / `OFF` | Toggles Web Audio chimes (`led.js#L356-359`) | Yes | Works well. |
| LED Header | `#led-fullscreen-btn` (`L33`) | `⛶ Fullscreen` | Toggles `requestFullscreen()` (`led.js#L361-367`) | **Minor UX Bug** | Label never updates to `✕ Exit Fullscreen` on `fullscreenchange` event. |
| LED Header | *(Missing)* | *(No Dashboard Return Link)* | — | **Missing** | No navigation link back to Owner Dashboard (`index.html`). |

---

### 35.5 Proposed & Improved Navigation Structure

1. **Unified, Deduplicated Top Bar (`index.html`):**
   - **Left:** Clickable Brand link (`.brand-section` as `<a href="#overview">` / button) returning to `Financial Health` and scrolling to top.
   - **Center (Desktop `>= 1024px`):** Clean 5-item primary navigation with crisp labels & active pill underline:
     1. `Financial Health` (`tab-overview`)
     2. `Menu Matrix` (`tab-matrix`)
     3. `Menu & Recipes` (`tab-recipes`)
     4. `Profit Simulator` (`tab-simulation`)
     5. `Orders & QR` (`tab-orders`, featuring a live pending-count badge synced from `orders.js`)
   - **Right Utility Cluster:**
     - **Active Restaurant Workspace Badge** (non-duplicate read-only tenant badge displaying `📍 <Restaurant Name> (<Currency>)`, or opens a clean workspace info/account dropdown rather than duplicating the Account button).
     - **Quick Launch Menu / Actions (or inside drawer on mobile):** Dynamic `Live LED` (`led.html?r=<active_id>`, **without** `?token=` in URL!) and `Guest Menu` (`order.html?r=<active_id>`).
     - **API Status Indicator (`#btn-refresh-health`):** Reports accurate toast (`"API Online"` on success, `"Backend unreachable"` on failure).
     - **Account / Sign In Button (`#btn-open-auth-modal`):** Shows user state (`Account` when signed in, `Sign In` when signed out).
   - **Mobile Navigation Drawer (`< 768px`):**
     - Add an accessible hamburger menu button (`#btn-mobile-menu`, `aria-expanded`, `aria-controls="mobile-nav-drawer"`, `min-width: 44px; min-height: 44px`) in `.app-header`.
     - Slides/opens a clean full-height mobile navigation drawer containing: active restaurant badge, all 5 workspace modules (with active state and pending order badge), quick links to `Live LED Screen` and `Guest QR Menu`, `API Status` check, and `Account / Sign Out`. Closes on item selection, `Escape`, or backdrop click.
     - On tablets (`768px–1023px`), display a clean horizontal segmented tab bar with comfortable touch targets (`min-height: 44px`) and proper wrapping/scrolling.
2. **Consistent Navigation on `order.html` & `led.html`:**
   - **`order.html`:** Keep streamlined guest-focused sticky header (logo/name click scrolls to top, table badge, search, category chips) + dynamically positioned `#co-active-order-bar` (placed *inside* `.co-header` so it never overlaps/gaps at any height!) + full responsive Pizza Club Sargodha guest footer (with `padding-bottom` clearance above the sticky `#co-cart-bar`).
   - **`led.html`:** Add a compact `← Dashboard` link (`index.html`), wire `?mode=hall` / `?mode=kitchen` (`initialMode`), update `#led-fullscreen-btn` label on `fullscreenchange`, clarify `#led-kitchen-auth-btn` (`Sign In` vs `Sign Out` with confirmation), and group controls cleanly into a responsive wrapping toolbar (or compact menu on `<640px`).

---

### 35.6 Responsive Design Issues & Fixes Required (`320px` to `1920px`)

#### Breakpoint Architecture Plan
| Viewport Class | Test Widths | Layout Behavior |
|---|---|---|
| **Small / Standard / Large Mobile** | `320px`, `375px`, `425px` | Single-column layouts, mobile hamburger drawer nav, stacked KPI cards (`1 col` at `<=375px`, `2 col` compact option at `425px`), stacked Menu Catalog table cards (zero horizontal overflow), stacked Recipe BOM ingredient cards, 1-col Scan Modal, full-width buttons (`min-height: 44px`), clamped chart tooltips, 1-col footer. |
| **Tablet Portrait & Landscape** | `768px`, `1024px` | `768px`: 2-column KPIs, 2-column benchmarks, 2-column matrix cards, 2-column footer, horizontal scrollable/wrapped tab bar, comfortable modals (`width: min(94vw, 680px)`). `1024px`: 4-column KPIs, full desktop tab bar, 2-column orders/simulation grids, 3-column LED board. |
| **Laptop & Desktop** | `1366px` | Full multi-column dashboard (`max-width: 1440px`), 4-column benchmarks, 3-column matrix cards, 3-column LED Kanban, 4-column footer grid. |
| **Large / Ultrawide Monitor** | `1920px+` | Centered container scaling smoothly (`max-width: 1600px` with balanced fluid horizontal padding `clamp(1rem, 3vw, 2.5rem)`), preventing stretched line lengths on forms and cards while giving Matrix/LED boards breathing room. |

#### Specific Responsive Defects Verified & Planned Fixes

| Area | Current Issue (File & Line) | Planned Responsive Fix |
|---|---|---|
| **Global Overflow Guard** | No root overflow protection; narrow screens (`320px`) break horizontally on `.panel-header`, `#menu-search-input`, and `.recipe-ing-row`. | Apply `overflow-x: clip` on `body`, fluid `.container` padding (`clamp(0.75rem, 2.5vw, 2rem)`), and `min-width: 0` on all flex/grid children. |
| **App Header & Mobile Menu** | `style.css#L51-L62`: fixed `padding: 0.85rem 2rem`, no mobile drawer, controls crowd at `320px–425px`. | Compact mobile header (`padding: 0.65rem 1rem`), move secondary controls & tabs into `#mobile-nav-drawer` below `768px`, keep brand + hamburger + Account cleanly visible. |
| **Panel Headers & Filter Bars** | `style.css#L263-L268`: `.panel-header` lacks `flex-wrap: wrap`; `index.html#L351` hardcodes `width: 220px` on `#menu-search-input`. | Add `flex-wrap: wrap; gap: 0.75rem` to `.panel-header` and `.gauge-header`; replace inline fixed widths with responsive classes (`width: 100%` on `<640px`, `flex: 1 1 180px` on tablet/desktop). |
| **Data Tables (Menu Catalog & Scan Review)** | `index.html#L361-L378`, `style.css#L876-L901`: 7-column desktop table requires horizontal panning on mobile. | On `<=768px`, transform `.menu-data-table` rows into clean stacked key-value cards via CSS (`display: block` + `td::before { content: attr(data-label); }`) with full-width wrapped action buttons; keep `#scan-review-rows` scrollable with sticky horizontal touch cue and responsive cell min-widths. |
| **Modals (`<dialog>`)** | `style.css#L1042-L1052`: `padding: 2rem`, no `max-height`/`overflow-y` on non-legal modals; `#scan-menu-modal` (`index.html#L684`) has inline `grid-template-columns: 1fr 1fr`. | Set `max-height: 90dvh; overflow-y: auto; width: min(94vw, 540px); padding: clamp(1rem, 3vw, 1.75rem)` on `dialog.app-modal`; move Scan Modal grid to CSS class `.scan-upload-grid` collapsing to `1fr` below `768px`; stack `.modal-footer` buttons cleanly on `<425px`. |
| **Recipe BOM Ingredient Rows** | `style.css#L1018-L1039`: 6-column `.recipe-ing-row` (`2fr 1fr 1fr 1fr 1fr auto`) crushes inputs on phones; `.recipe-summary-bar` does not wrap. | Collapse `.recipe-ing-row` to a 2-column mobile card grid (`name` full-width, `qty/unit/cost` paired, subtotal + delete aligned) below `640px`; add `flex-wrap: wrap; gap: 0.75rem` to `.recipe-summary-bar`. |
| **SVG Sales Chart & Tooltip** | `dashboard.js#L331-L339`, `style.css#L1235-L1250`: `white-space: nowrap` tooltip centered on `posX` overflows left/right viewport edges on `320px–425px`. | Clamp tooltip `left` within container bounds (`Math.max(halfW, Math.min(containerW - halfW, posX))`), allow `white-space: normal; max-width: 240px`, and make SVG height/labels readable on narrow viewports. |
| **Guest QR Page (`order.html`)** | `order.css#L76` (`minmax(280px, 1fr)` tight at `320px`), `order.css#L394` (hardcoded `top: 98px` on `#co-active-order-bar`), `order.css#L209` (`.qr-bulk-inputs` fixed 2 cols). | Use `minmax(min(100%, 260px), 1fr)` on `.co-grid`; nest `#co-active-order-bar` inside sticky `.co-header` (eliminating hardcoded `top: 98px`); stack `.qr-bulk-inputs` at `<=375px`; add safe-area padding above sticky `#co-cart-bar`. |
| **Touch Targets & Typography** | `.btn-xs` (~24px), `.btn-sm` (~32px), `.co-stepper button` (~33px) below 44px touch guidance. | Under `@media (pointer: coarse)` / `max-width: 768px`, raise interactive button/tab/chip `min-height: 44px` and stepper buttons to `40px–44px` with `touch-action: manipulation`; apply `clamp()` typography for `.brand-title`, `.kpi-val`, `.gauge-pct-huge`, `.hero-delta-val`. |
| **LED Screen (`led.html`)** | `order.css#L217-L230`: controls wrap poorly at `320px–425px`; no tablet 2-col intermediate layout. | Stack LED header cleanly on `<640px` with full-tap-width controls; 1-col `<768px`, 2-col `768px–1023px`, 3-col `>=1024px`. |

---

### 35.7 Pizza Club Sargodha Footer — Details, Sources & Verification Notes

#### Verified Directory-Listed Business Information (To Be Rendered)
- **Business Name:** `Pizza Club Sargodha` (with circular emblem `assets/logo.png?v=3` and tagline `Taste Never Before...`)
- **Short Restaurant Introduction:** Authentic pizza and fast-food kitchen serving Sargodha with dine-in tabletop QR ordering and real-time kitchen service.
- **Directory-Listed Address:** `Kachery Road, Near Circuit House, Awan Colony, Sargodha, Punjab, Pakistan`
  - **Google Maps Directions Link:** `https://www.google.com/maps/dir/?api=1&destination=Pizza+Club+Sargodha,+Kachery+Road,+Near+Circuit+House,+Awan+Colony,+Sargodha,+Punjab,+Pakistan` (`target="_blank" rel="noopener noreferrer"`)
- **Directory-Listed Contact Numbers (Clickable `tel:` links):**
  - [`+92 48 3721655`](tel:+92483721655)
  - [`+92 48 3729875`](tel:+92483729875)
  - [`+92 300 1100755`](tel:+923001100755)
- **Facebook Listing:** `https://www.facebook.com/profile.php?id=100057428110005` (`target="_blank" rel="noopener noreferrer"`)
- **Useful Navigation Links:**
  - On `index.html`: Financial Health, Menu Matrix, Menu & Recipes, Profit Simulator, Orders & QR, dynamic Live LED Screen link (`#footer-kds-link`).
  - On `order.html`: Top of Menu (`#top`), View Cart trigger, Active Order Tracker trigger.
- **Copyright & Legal Line (Centered Bottom Bar):**
  - `© 2026 Pizza Club Sargodha · All rights reserved · Privacy Policy | Terms of Service`
  - Subtle factual footnote: *"Address, phone numbers, and Facebook profile reflect publicly listed directory information."*

#### Strict Accuracy Guardrails & Items Flagged for Owner Confirmation
- **No Fabricated Details:** The footer will **NOT** include any invented email address, custom domain website, WhatsApp/Instagram/TikTok accounts, or delivery fees/opening hours.
- **Directory vs. Menu Flyer Discrepancy (Flagged for Owner Confirmation):**
  - Public directory listing provided: `+92 48 3721655`, `+92 48 3729875`, `+92 300 1100755`, address *"Kachery Road, Near Circuit House, Awan Colony, Sargodha, Punjab, Pakistan"*.
  - Existing menu OCR fixture in repo ([tests/fixtures/pizza_club_sargodha_menu.txt](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/tests/fixtures/pizza_club_sargodha_menu.txt#L1-L6)) lists: *"KATCHERY ROAD, SARGODHA"*, `Tel: 048-3729875, 3729810, 3721755`, `Mob: 300-6056646, 764299, 8604755`, and *"TIMING: 9:00 am to 2:00 am"*.
  - **Action Required by Owner:** Please confirm which primary landline/mobile numbers and exact opening hours should be treated as official; until confirmed, the footer displays the 3 directory-listed numbers above with a clear directory-listed disclaimer and **does not** claim official verification.

---

### 35.8 Files Requiring Modification (Planned Change Manifest)

| Priority | File Path | Planned Modifications (Minimal, Surgical, Logic-Preserving) |
|---|---|---|
| **P0 (Supabase & Backend)** | `backend/routes/menu.py` | Define `_unpack_name_and_description()` to fix `NameError` at `L327`. |
| **P0 (Supabase & Backend)** | `backend/routes/engine.py` | Switch `save_daily_financials` to `.upsert(..., on_conflict="restaurant_id,date")`; filter `.eq("is_active", True)` in `get_menu_matrix()`. |
| **P0 (Supabase & Backend)** | `backend/services/supabase_client.py` & `backend/routes/auth.py` | Use an ephemeral anon-key Supabase client for `sign_in_with_password()` so the shared service-role singleton is never mutated across concurrent threads. |
| **P0 (Supabase & Backend)** | `backend/routes/orders.py` | On transition to `completed` (when previous status != `completed`), idempotently insert order line quantities into `item_sales_logs` so Kasavana-Smith Matrix receives live sales volume; validate state transitions cleanly. |
| **P0 (Supabase & DB)** | `database/schema.sql` & `database/migrations/006_harden_profiles_rls.sql` *(optional new migration)* | Add `005_payment_details.sql` column into `schema.sql`; provide SQL migration to restrict `profiles` RLS `INSERT`/`UPDATE` so users cannot self-modify `restaurant_id` or `role`. |
| **P1 (Security & Integration)** | `frontend/js/api.js` | Fix `showToast()` XSS by using `textContent` instead of `innerHTML`. |
| **P1 (Security & Integration)** | `frontend/js/orders.js` | Stop calling `loadPaymentSettings()` inside `startPolling()` (call once on session load); remove `&token=<JWT>` from `openLedBoard()` URL; update navbar pending-order badge count. |
| **P1 (Navbar & Security)** | `frontend/js/app.js` | Wire mobile drawer toggle (`#btn-mobile-menu`), fix `#btn-refresh-health` toast to reflect real online/offline status, dynamically set `#footer-kds-link` & navbar `Guest Menu`/`Live LED` hrefs from `api.getRestaurant()?.id`, remove duplicate `#btn-open-branch-modal` collision, and remove hardcoded owner auto-login (subject to owner confirmation on demo vs login-required mode). |
| **P1 (Navbar & UX)** | `frontend/js/led.js` & `frontend/led.html` | Remove hardcoded credentials from HTML `value="..."` & JS, strip `?token=` if ever present, wire `initialMode`, update fullscreen button label on `fullscreenchange`, add confirmation before Kitchen Sign Out, add `← Dashboard` link. |
| **P1 (UX Fixes)** | `frontend/js/customer-order.js`, `frontend/js/matrix.js`, `frontend/js/menu.js`, `frontend/js/dashboard.js`, `frontend/js/simulation.js` | Keep `trackTimer` active when confirmation modal closes (`customer-order.js`); reconcile hidden `Puzzles` count/display (`matrix.js`); sync recipe modal inputs to state + add `data-label` cells for mobile cards + fix `+-` negative margin (`menu.js`); clamp SVG chart tooltip within viewport + fix `NO_DATA` badge class (`dashboard.js`); cache 30-day baseline for `computeLocalPreview()` (`simulation.js`). |
| **P2 (Navbar, Responsive & Footer)** | `frontend/index.html`, `frontend/order.html`, `frontend/css/style.css`, `frontend/css/order.css` | Implement deduplicated header + mobile hamburger drawer, full responsive CSS across `320px–1920px` (tables -> cards, modal `90dvh`, stacked recipe/scan layouts, 44px touch targets, deduplicated `.navbar-logo` & `.matrix-stats-bar`), and the responsive Pizza Club Sargodha directory-listed footer on `index.html` and `order.html`. |
| **P3 (Tests)** | `tests/test_menu_scan.py`, `tests/test_phase1_remediation.py`, `tests/test_orders.py`, `tests/test_migrations.py` | Add unit tests covering description-only menu PUT, daily financials same-day upsert, archived items excluded from matrix, completed order -> `item_sales_logs` sync, and updated HTML/footer/nav static assertions. |

---

### 35.9 Implementation Sequence

1. **Phase 1 — Supabase Backend & Data Integrity Fixes:**
   - Fix `menu.py` `_unpack_name_and_description` crash, `engine.py` daily upsert & active-only matrix filter, `supabase_client.py`/`auth.py` thread-safe sign-in, `orders.py` completed-order sales-log sync, and `schema.sql` alignment (+ optional RLS hardening SQL migration).
   - Run all Python tests and add new regression tests.
2. **Phase 2 — Frontend Integration, Security & Navbar Redesign:**
   - Sanitize `api.js` `showToast()`, fix `orders.js` 5-second payment-form overwrite & remove URL JWT token, fix `app.js` health check toast & dynamic tenant links, fix `led.js` `initialMode`/fullscreen/sign-out, and remove duplicate navbar controls + implement mobile navigation drawer (`index.html`, `led.html`, `order.html`).
   - Confirm owner preference on removing hardcoded auto-login credentials before replacing default-login behavior.
3. **Phase 3 — Full Responsive Design (`320px`–`1920px`):**
   - Refactor `style.css` and `order.css` with consistent breakpoints (`320px`, `375px`, `425px`, `768px`, `1024px`, `1366px`, `1920px`), responsive mobile menu-catalog table cards, stacked recipe/scan modal layouts, viewport-clamped chart tooltips, `90dvh` scrollable dialogs, nested `#co-active-order-bar`, and `44px` mobile touch targets.
4. **Phase 4 — Pizza Club Sargodha Restaurant Footer:**
   - Update global footer in `index.html` and add matching responsive guest footer in `order.html` with directory-listed address + Google Maps directions link, 3 clickable `tel:` numbers, Facebook link, useful navigation links, copyright + Privacy Policy/Terms modals, and directory-source note.
5. **Phase 5 — Automated & Cross-Viewport Verification:**
   - Run full Python `unittest` suite, Node JS syntax checks, and live viewport inspection across all 7 required widths (`320px` to `1920px`).

---

### 35.10 Testing Checklist

#### A. Supabase Integration & Backend API Checklist
- [ ] `POST /api/v1/auth/signup`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me` succeed without mutating singleton service-role headers.
- [ ] Unauthenticated requests to `/api/v1/*` (except `/auth/login`, `/auth/signup`, `/public/*`) return `401`.
- [ ] Cross-tenant requests return `404` / empty isolated lists; no restaurant can read/edit another tenant's menu, recipes, financials, orders, or payment settings.
- [ ] `POST /api/v1/daily-financials` succeeds on first save AND updates cleanly when re-submitted for the same date (no HTTP 500).
- [ ] `PUT /api/v1/menu/<id>` succeeds when sending `{ "description": "..." }` without `name`.
- [ ] `GET /api/v1/menu-matrix` excludes archived (`is_active=false`) dishes and reflects sales volume from completed orders.
- [ ] `GET/PUT /api/v1/orders/payment-settings` saves and persists without being overwritten during 5-second order polling.
- [ ] `POST /api/v1/public/restaurants/<id>/orders` ignores client-supplied prices and persists `orders` + `order_items`.
- [ ] Existing 106+ unit tests + new regression tests pass (`python -m unittest discover -s tests`).

#### B. Navbar & Navigation Checklist
- [ ] Zero duplicate or misleading buttons in `index.html`, `order.html`, and `led.html`.
- [ ] Clicking brand logo/title returns to Financial Health overview (`index.html`) or scrolls to top (`order.html`).
- [ ] All 5 primary tabs switch views cleanly and sync active state between desktop tabs, mobile drawer, and footer links.
- [ ] Mobile hamburger menu (`<768px`) opens, traps/manages focus cleanly, closes on link click / `Escape` / backdrop tap, and exposes all workspace actions.
- [ ] `#btn-refresh-health` displays error toast when backend is unreachable and success toast only when `status === "healthy"`.
- [ ] Live LED link (`index.html` header/drawer/footer) uses active tenant `restaurant.id` dynamically and does **not** put JWT in URL query string.
- [ ] `led.html` respects `?mode=kitchen` / `?mode=hall`, updates fullscreen button text, confirms before Sign Out, and provides `← Dashboard` navigation.

#### C. Responsive Design Viewport Checklist (Zero Horizontal Scroll, Zero Overlap)
- [ ] **`320px`** (Small mobile): Header + hamburger fit cleanly; KPIs 1-col; Menu table renders as readable stacked cards; Recipe & Scan modals scroll inside `90dvh`; chart tooltip stays inside viewport; `order.html` grid & cart bar have zero overflow; footer 1-col.
- [ ] **`375px`** (iPhone SE / standard mobile): All forms, sliders, order cards, and touch targets (`>=44px`) comfortable and unclipped.
- [ ] **`425px`** (Large mobile): Clean spacing, no awkward orphan wrapping in headers or modal footers.
- [ ] **`768px`** (Tablet portrait): 2-column grids (KPIs, benchmarks, matrix cards, footer); smooth tab navigation; modals centered nicely.
- [ ] **`1024px`** (Tablet landscape / small laptop): Full desktop tab navbar, 4-column KPIs, 2-column simulation/orders layout, 3-column LED board.
- [ ] **`1366px`** (Standard laptop): Full dashboard layout with balanced card widths, clean table spacing, and 4-column footer.
- [ ] **`1920px`** (Desktop / ultrawide): Centered max-width container without excessive line length or stretched forms.

#### D. Pizza Club Sargodha Footer Checklist
- [ ] Displays exact business name (**Pizza Club Sargodha**), logo, tagline, and short restaurant introduction.
- [ ] Displays exact directory-listed address with working Google Maps directions link (`target="_blank" rel="noopener noreferrer"`).
- [ ] All 3 contact numbers (`+92 48 3721655`, `+92 48 3729875`, `+92 300 1100755`) are clickable `tel:` links.
- [ ] Facebook listing URL (`https://www.facebook.com/profile.php?id=100057428110005`) opens safely in a new tab.
- [ ] Zero invented email addresses, official websites, or extra social links.
- [ ] Includes factual directory-listed note (does not claim official restaurant verification) and keeps centered `© 2026 Pizza Club Sargodha · All rights reserved · Privacy Policy | Terms of Service` with working modals.
- [ ] Renders responsively without overflow on `index.html` and `order.html` across all 7 test widths.

---

## 36. Implementation & Verification Log (Phases 1–5)

**Execution Date:** 2026-12-01  
**Scope Executed:** Phases 1–5 from Section 35.8–35.10, including full removal of hardcoded Pizza Club auto-login credentials and implementation of secure manual authentication.

### 36.1 Summary of Implemented Changes by File

| File Path | Changes Implemented |
|---|---|
| `backend/services/supabase_client.py` | Added `create_auth_client()` so user-facing `sign_in_with_password()` uses an isolated ephemeral Supabase client and never mutates the shared service-role singleton across threads. |
| `backend/middleware/auth.py` & `backend/middleware/__init__.py` | Added and exported `@require_roles(*allowed_roles)` RBAC decorator (`403 INSUFFICIENT_ROLE` fail-closed). |
| `backend/routes/auth.py` | Wired `_sign_in_with_password_isolated()` in both `signup` and `login`. |
| `backend/routes/menu.py` | Defined `_unpack_name_and_description()` to eliminate the `NameError` crash on description-only `PUT /api/v1/menu/<id>`. |
| `backend/routes/engine.py` | Added `@require_roles("owner", "admin", "manager")` to `POST /api/v1/daily-financials`; handled Postgres `23505` duplicate-key exceptions by updating the existing `(restaurant_id, date)` row (`200`, `updated: True`); added `.eq("is_active", True)` filter to `GET /api/v1/menu-matrix`. |
| `backend/routes/orders.py` | Added `@require_roles("owner", "admin", "manager")` to `PUT /api/v1/orders/payment-settings`; added idempotent `_sync_completed_order_sales()` so transitioning an order into `completed` records line quantities into `item_sales_logs` without double-counting. |
| `database/schema.sql` & `database/migrations/006_harden_profiles_rls.sql` | Synced `restaurants.payment_details JSONB` (migration `005`) into `schema.sql`; authored `006_harden_profiles_rls.sql` (and mirrored in `schema.sql`) with `public.current_user_role()` to prevent authenticated PostgREST callers from self-modifying `profiles.restaurant_id` or escalating `profiles.role`. |
| `frontend/js/api.js` | Replaced `toast.innerHTML` with safe `document.createElement` + `textContent` (`role="status"`), eliminating the toast DOM XSS sink. |
| `frontend/js/app.js` | Removed all hardcoded credentials and `autoConnectDefaultWorkspace()`; implemented manual session bootstrap & Sign In / Create Account (with currency selector) / Sign Out; wired clickable brand home link, accessible `<dialog>` mobile navigation drawer (`#mobile-nav-drawer`), dynamic tenant-scoped `Guest Menu` & `Live LED` links (zero JWT in URL, zero hardcoded UUID), light-dismiss on app modals, and accurate health check toasts. |
| `frontend/js/orders.js` | Removed `loadPaymentSettings()` from 5-second `startPolling()` loop (fixing unsaved form overwrites); removed `&token=<JWT>` from `openLedBoard()` URL; synced pending order counts to `#nav-orders-badge` & `#drawer-orders-badge`; refreshed Menu Matrix on order completion. |
| `frontend/js/led.js` & `frontend/led.html` | Removed all hardcoded credentials from HTML `value="..."` attributes and JS + removed `tryAutoConnect()`; scrubbed any legacy `?token=` URL param via `history.replaceState`; wired `?mode=hall` / `?mode=kitchen`; added `← Dashboard` link; added `fullscreenchange` button text sync; required confirmation before Kitchen Sign Out; gated kitchen action buttons behind authenticated access. |
| `frontend/js/customer-order.js` | Preserved background `trackTimer` when `#co-success-modal` is closed so `#co-active-order-bar` stays live; wired `#co-brand-home` and guest footer quick links. |
| `frontend/js/dashboard.js` | Fixed `NO_DATA` badge to neutral (`status-neutral`); removed dead `#prime-gauge-pointer`; clamped SVG chart tooltip horizontally within container bounds; fixed currency-agnostic validation toast & update/insert toast wording. |
| `frontend/js/matrix.js` | Merged high-margin low-volume (`puzzles`) dishes into `All-Stars` with a `💎 High Margin · Promote` badge when `#quadrant-puzzles-list` is absent so zero dishes vanish and counts match displayed cards; fixed negative margin formatting (`+-$` -> `-$` in rose). |
| `frontend/js/menu.js` | Added `data-label` attributes on Menu Catalog table cells for responsive mobile card stacking; synced all 4 recipe BOM inputs to `state.recipeIngredients` on `input` (preventing data loss on add/remove row); fixed negative margin formatting. |
| `frontend/js/simulation.js` | Cached trailing-30-day backend baseline in `state.lastBaseline` for `computeLocalPreview()`, eliminating the 1-day vs 30-day slider jump. |
| `frontend/index.html`, `frontend/order.html`, `frontend/css/style.css`, `frontend/css/order.css` | Redesigned deduplicated sticky header + accessible `<dialog>` mobile drawer (`<768px`); implemented responsive breakpoints (`320px`, `375px`, `425px`, `640px`, `768px`, `1024px`, `1120px`, `1680px/1920px+`), `@container (max-width: 680px)` stacked mobile table cards, scrollable `90dvh` modals with `overscroll-behavior: contain`, fluid `clamp()` typography, `44px` coarse-pointer touch targets, nested sticky `#co-active-order-bar`, and the responsive **Pizza Club Sargodha** directory-listed footer on both `index.html` and `order.html`. |
| `tests/test_menu_scan.py`, `tests/test_phase1_remediation.py`, `tests/test_orders.py`, `tests/test_migrations.py` | Added 8 regression tests covering description-only menu update, same-day daily financials upsert, archived items excluded from matrix, RBAC 403 enforcement, isolated auth client, completed-order sales-log idempotent sync, migration `006`, zero hardcoded creds/URL JWTs/toast XSS, mobile drawer, and Pizza Club Sargodha footer details. |

### 36.2 Actual Verification Results

| Verification Check | Command / Method | Result |
|---|---|---|
| **Python Automated Test Suite** | `.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"` | **PASSED — 114 / 114 tests OK** (`9.386s`, 0 failures, 0 errors) |
| **JavaScript Syntax Validation** | `node -c frontend/js/*.js` | **PASSED — 9 / 9 modules OK** (`api.js`, `app.js`, `customer-order.js`, `dashboard.js`, `led.js`, `matrix.js`, `menu.js`, `orders.js`, `simulation.js`) |
| **Static Security Audit Checks** | Automated assertions in `tests/test_orders.py` | **PASSED** — Verified zero hardcoded credentials in `index.html`, `order.html`, `led.html`, `app.js`, `led.js`; zero `&token=` in `orders.js`; zero `toast.innerHTML` in `api.js`; zero hardcoded tenant UUID in `index.html`; all Pizza Club Sargodha directory details present on `index.html` and `order.html`. |
| **Live Chrome Viewport Testing (`320px`–`1920px`)** | `browser` subagent via Chrome DevTools MCP | **NOT VERIFIED IN THIS SESSION** — Chrome DevTools MCP server was unavailable in the browser agent environment (`chrome_devtools` tools not exposed). Manual verification in Chrome DevTools responsive mode at `320px`, `375px`, `425px`, `768px`, `1024px`, `1366px`, and `1920px` is recommended before deploying to production. |
| **Live Supabase SQL Migration Execution** | Manual Supabase SQL Editor required | **NOT EXECUTED** (strict non-destructive DB policy). Run `database/migrations/006_harden_profiles_rls.sql` (and `005_payment_details.sql` if not already applied) in Supabase SQL Editor, and rotate the previously exposed owner password in Supabase Auth. |


---

## 37. Enterprise-Grade SaaS Security Implementation & Verification Report

**Completed:** 2026-12-01  
**Scope:** End-to-end SaaS security hardening across Authentication, Supabase PostgreSQL RLS & Permissions, Backend RBAC & API Protection, Frontend XSS & Session Security, Infrastructure/Deployment Headers, and Automated Security Testing (zero production database mutations, zero secret exposure, zero feature regressions).

### 37.1 Vulnerabilities Discovered & Remediated

| # | Severity | Category | Vulnerability Discovered | Enterprise Fix Implemented |
|---|---|---|---|---|
| 1 | **CRITICAL** | Auth & Token Storage | JWT access tokens were stored in `localStorage` (`rme_auth_token`) in `api.js` and `led.js`, exposing bearer tokens to any XSS payload. | Migrated sessions to `HttpOnly; SameSite=Lax` (`Secure` in production/HTTPS) `rme_session` cookies issued by Flask, kept fallback tokens strictly in JS memory, and proactively purged legacy `localStorage` auth keys on boot and sign-out. |
| 2 | **CRITICAL** | Auth & Brute-Force | `/api/v1/auth/login`, `/signup`, and password resets had zero brute-force lockout or rate limiting, and no server-side `/logout` or `/forgot-password` endpoints. | Added thread-safe `SlidingWindowRateLimiter` (`backend/middleware/rate_limit.py`) with 5-attempt account lockout (`429` + `Retry-After`), 15/15m login IP limit, 5/hr signup IP limit, 5/15m password reset limit, `POST /api/v1/auth/logout` (token revocation + cookie clear), and anti-enumeration `POST /api/v1/auth/forgot-password`. |
| 3 | **CRITICAL** | JWT Validation | Middleware delegated tokens straight to `supabase.auth.get_user()` without pre-validating `alg != none`, `exp`, `aud`, or `iss`. | Added `_validate_jwt_claims()` in `backend/middleware/auth.py` rejecting `alg: none` / empty alg (`401 INVALID_TOKEN`), expired `exp` (`401 TOKEN_EXPIRED`), wrong `aud` (`401 INVALID_TOKEN_AUDIENCE`), and mismatched `iss` (`401 INVALID_TOKEN_ISSUER`) before cryptographic verification via Supabase Auth. |
| 4 | **CRITICAL** | Backend RBAC | Only 2 routes enforced `@require_roles`; 13 protected endpoints (`GET /daily-financials`, `GET /menu-matrix`, `POST /simulation/run`, all `menu` CRUD/recipe/scan/bulk routes, `orders` routes) allowed any authenticated role (including `cashier` / `member`) full financial & menu access. | Implemented canonical deny-by-default role hierarchy (`platform_admin`, `owner`, `admin`, `manager`, `cashier`, `member`), `@require_platform_admin`, and applied explicit `@require_roles(*MANAGEMENT_ROLES)` / `@require_roles(*OPERATIONS_ROLES)` / `@require_roles(*ALL_AUTHENTICATED_ROLES)` to **every single protected API endpoint**. |
| 5 | **HIGH** | Database & RLS | Direct `anon` PostgREST privileges were not revoked, `SECURITY DEFINER` helpers lacked pinned `search_path`, `profiles.role` CHECK lacked `platform_admin`/`cashier`, and RLS policies on `daily_financials`/`menu_items`/`recipes`/`profiles` did not restrict lower-privilege roles. | Created reversible Migration `007_enterprise_security_rls_and_roles.sql` (plus `.down.sql` rollback) pinning `SET search_path = public, pg_temp`, revoking all table access from `anon`, revoking `INSERT`/`DELETE` on `profiles`/`restaurants` from `authenticated`, expanding `chk_profiles_role`, and enforcing role-aware RLS across all 8 tables. |
| 6 | **HIGH** | CSRF Protection | Adding cookie authentication without origin validation would expose mutating API routes to cross-site request forgery. | Enforced strict `_is_origin_allowed()` check (`Origin`/`Referer` against same-origin host and `Config.CORS_ORIGINS`) on all cookie-authenticated `POST`/`PUT`/`PATCH`/`DELETE` requests (`403 CSRF_ORIGIN_MISMATCH`). |
| 7 | **HIGH** | CORS Misconfiguration | Production default CORS regex `r"https://.*\.vercel\.app"` allowed any third-party Vercel subdomain to send credentialed cross-origin requests. | Tightened production CORS regex in `backend/config.py` to `r"https://restaurant-money-engine(?:-[a-z0-9-]+)?\.vercel\.app"`. |
| 8 | **HIGH** | DoS & File Upload | No `MAX_CONTENT_LENGTH` limit (Flask's default `None` caused `setdefault` to be a no-op, and `get_json(silent=True)` could swallow `413`), and `/api/v1/menu/scan` accepted arbitrary MIME types and unbounded image payloads. | Enforced `MAX_CONTENT_LENGTH = 5 * 1024 * 1024` explicitly + `@app.before_request` early `413 PAYLOAD_TOO_LARGE` rejection in `backend/app.py`, and enforced `image/jpeg|png|webp` allow-list + 4 MB decoded image cap in `backend/routes/menu.py`. |
| 9 | **MEDIUM** | Input / Filter Injection | Dynamic `item_id` path segments in `menu.py` were passed straight to `.eq("id", item_id)` without character validation. | Added `_SAFE_ITEM_ID_RE` (`^[A-Za-z0-9_-]{1,128}$`) validation across `PUT/DELETE /menu/<id>` and `GET/POST /menu/<id>/recipe`, rejecting SQLi/PostgREST filter metacharacters immediately with `404`. |
| 10 | **MEDIUM** | Secret Exposure in URLs | `backend/services/menu_scanner.py` passed `GEMINI_API_KEY` in the URL query string (`?key=...`), risking leakage into proxy/provider access logs. | Moved Gemini authentication to the `x-goog-api-key` HTTP request header. |
| 11 | **MEDIUM** | Frontend XSS & Access Gate | Unauthenticated visitors could dismiss `#auth-modal` and view empty dashboard tabs behind it; SVG/tooltip date labels in `dashboard.js`, `data-id` attributes in `menu.js`, and numeric fields in `matrix.js`/`menu.js` lacked explicit escaping/coercion. | Added `#auth-lock-screen` + `.workspace-locked` CSS gate hiding dashboard tabs until `/api/v1/auth/me` verifies a session; added role-aware tab visibility; escaped `dateLabel`/`dayLabel`/`item.id` and coerced numeric template interpolations. |
| 12 | **MEDIUM** | HTTP Security Headers | Missing `Content-Security-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/*`, and static asset security headers in `vercel.json`. | Added CSP, `Permissions-Policy`, and `Cache-Control: no-store, no-cache, must-revalidate, private` in `backend/app.py` plus static response headers in `vercel.json`. |

### 37.2 Files Modified & Created

- **New Backend Module:** [`backend/middleware/rate_limit.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/middleware/rate_limit.py)
- **Modified Backend Core & Routes:**
  - [`backend/middleware/auth.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/middleware/auth.py)
  - [`backend/middleware/__init__.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/middleware/__init__.py)
  - [`backend/routes/auth.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/routes/auth.py)
  - [`backend/routes/engine.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/routes/engine.py)
  - [`backend/routes/simulation.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/routes/simulation.py)
  - [`backend/routes/menu.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/routes/menu.py)
  - [`backend/routes/orders.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/routes/orders.py)
  - [`backend/services/menu_scanner.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/services/menu_scanner.py)
  - [`backend/config.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/config.py)
  - [`backend/app.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/app.py)
- **New & Updated Database Migrations:**
  - [`database/migrations/007_enterprise_security_rls_and_roles.sql`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/database/migrations/007_enterprise_security_rls_and_roles.sql)
  - [`database/migrations/007_enterprise_security_rls_and_roles.down.sql`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/database/migrations/007_enterprise_security_rls_and_roles.down.sql)
  - [`database/schema.sql`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/database/schema.sql)
- **Modified Frontend Files:**
  - [`frontend/js/api.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/api.js)
  - [`frontend/js/app.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/app.js)
  - [`frontend/js/led.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/led.js)
  - [`frontend/js/dashboard.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/dashboard.js)
  - [`frontend/js/matrix.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/matrix.js)
  - [`frontend/js/menu.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/menu.js)
  - [`frontend/js/orders.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/orders.js)
  - [`frontend/index.html`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/index.html)
  - [`frontend/css/style.css`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/css/style.css)
- **Modified Deployment & Dependencies:**
  - [`vercel.json`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/vercel.json)
  - [`requirements.txt`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/requirements.txt) & [`backend/requirements.txt`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/requirements.txt)
- **New Automated Security Test Suite:**
  - [`tests/test_security_enterprise.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/tests/test_security_enterprise.py)

### 37.3 Database Migration & Rollback Instructions

**Apply (Non-Destructive — zero rows deleted or modified):**
1. Open Supabase Dashboard → **SQL Editor**.
2. Ensure migrations `001` through `006` have been applied (`005_payment_details.sql` and `006_harden_profiles_rls.sql`).
3. Run [`database/migrations/007_enterprise_security_rls_and_roles.sql`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/database/migrations/007_enterprise_security_rls_and_roles.sql) inside a transaction (`BEGIN; ... COMMIT;`).
4. Verify with `SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public';` (all 8 tables must show `rowsecurity = true`) and `SELECT grantee, table_name, privilege_type FROM information_schema.role_table_grants WHERE grantee = 'anon' AND table_schema = 'public';` (must return 0 rows).

**Rollback (Reversible & Non-Destructive):**
1. Run [`database/migrations/007_enterprise_security_rls_and_roles.down.sql`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/database/migrations/007_enterprise_security_rls_and_roles.down.sql) in Supabase SQL Editor.
2. Restores Migration `006` baseline RLS policies while keeping tenant isolation intact and preserving any rows using `'platform_admin'` or `'cashier'`.

### 37.4 Security Tests Executed & Actual Results

All tests ran strictly against mocked Supabase auth/database layers and static repository files (non-destructive):

| Verification Command | Scope Covered | Actual Result |
|---|---|---|
| `.\.venv\Scripts\python -m unittest tests/test_security_enterprise.py -v` | 16 enterprise security tests covering: broken auth, brute-force account lockout & IP rate limits, JWT manipulation (`alg:none`, expired `exp`, wrong `aud`/`iss`), 4-role RBAC matrix (`platform_admin`, `owner`, `manager`, `cashier`), signup privilege escalation, IDOR & cross-tenant isolation, Migration 007 + rollback static verification, SQLi/PostgREST filter injection, XSS & zero `localStorage` JWT, `HttpOnly`/`SameSite=Lax` cookie login/logout & CSRF Origin checks, password policy & anti-enumeration reset, 5 MB payload `413` & scan MIME validation, CSP/headers/tightened CORS & Gemini header auth. | **16/16 PASSED** (0.325s) |
| `.\.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"` | Complete project regression + security test suite (`test_menu_scan`, `test_migrations`, `test_orders`, `test_phase1_remediation`, `test_phase2`, `test_phase3`, `test_phase4_auth_and_live_frontend`, `test_phase5_production`, `test_security_enterprise`). | **130/130 PASSED** (3.350s) |
| `node --check frontend/js/*.js` | JavaScript ES module syntax validation across all 9 frontend scripts. | **9/9 PASSED** (`ALL JS FILES SYNTAX OK`) |
| `.\.venv\Scripts\python -m pip list` | Dependency version audit: `Flask 3.1.3`, `Werkzeug 3.1.9`, `Jinja2 3.1.6`, `PyJWT 2.15.1`, `httpx 0.28.1`, `flask-cors 6.0.5`, `gunicorn 26.2.0`, `supabase 2.13.0`, `pillow 13.0.0`. | **Current stable versions verified** (explicitly pinned floors for `httpx>=0.27.0` and `PyJWT>=2.8.0` added to `requirements.txt`). |

### 37.5 Remaining Risks & Production Recommendations

1. **Process-Local Rate Limiters on Serverless (Vercel):** `backend/middleware/rate_limit.py` and `orders.py` use in-memory sliding windows. Across multiple serverless cold starts or horizontal workers, counters do not synchronize globally. **Recommendation:** Enable Vercel WAF rate-limiting rules on `/api/v1/auth/*` and `/api/v1/public/restaurants/*/orders`, or back `SlidingWindowRateLimiter` with Upstash Redis.
2. **Public LED Board `payment_ref` Field:** `GET /api/v1/public/restaurants/<id>/led` currently returns `payment_ref` (manual JazzCash/Easypaisa/Bank reference code) because kitchen staff verify manual transfer references on the LED screen and existing `tests/test_orders.py` enforces this behavior. **Recommendation:** For deployments requiring stricter PII minimization on dining-hall displays, mask `payment_ref` to its last 4 characters on unauthenticated LED responses while showing the full reference only to authenticated kitchen/cashier sessions.
3. **CSP `'unsafe-inline'` for Styles:** `Content-Security-Policy` allows `style-src 'self' 'unsafe-inline'` because existing HTML templates use inline `style="..."` attributes (`script-src` strictly disallows `'unsafe-inline'`). Refactoring inline styles into CSS classes will allow removing `'unsafe-inline'` from `style-src`.
4. **Live Database Backup & Recovery (PITR):** Database backup configuration lives in the Supabase cloud console rather than the codebase. **Recommendation:** Enable Daily Backups (and Point-in-Time Recovery / PITR on Supabase Pro) and test quarterly restore drills into a staging Supabase project before rolling out schema changes.

### 37.6 Manual Production Verification Checklist

Because this security run intentionally did not mutate live cloud infrastructure or credentials, perform these steps directly in your production consoles:

1. **Rotate Previously Exposed Credentials:** In Supabase Dashboard → **Authentication → Users**, reset the password for the previously hardcoded Pizza Club owner account, and rotate `SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `GEMINI_API_KEY` if they were ever shared or committed outside Vercel Environment Variables.
2. **Apply Database Migrations `006` & `007`:** Execute `database/migrations/006_harden_profiles_rls.sql` (if not already applied) and `database/migrations/007_enterprise_security_rls_and_roles.sql` in the Supabase SQL Editor.
3. **Verify Production Environment Variables in Vercel:** Confirm `FLASK_ENV=production`, `FLASK_DEBUG=false`, strong 32+ char `SECRET_KEY`, backend-only `SUPABASE_SERVICE_ROLE_KEY`, and exact `CORS_ORIGINS` (your production domain only).
4. **Configure Supabase Auth Password Reset Redirect URL:** In Supabase Dashboard → **Authentication → URL Configuration**, set the Site URL and Redirect URLs to your HTTPS production domain (`https://restaurant-money-engine.vercel.app`) so `POST /api/v1/auth/forgot-password` emails redirect safely.
5. **Live Browser Verification:** After deploying to Vercel, open Chrome DevTools → **Application → Cookies / Local Storage** to confirm `rme_session` is set with `HttpOnly`, `Secure`, and `SameSite=Lax`, `localStorage` contains zero JWT tokens, and the unauthenticated dashboard shows the `#auth-lock-screen` card.


---

## 38. Deployment Fix & Minimal Pizza Club Sargodha Footer Update

**Completed:** 2026-12-01

### 38.1 Root Cause of Stale Production UI & Deployment Resolution

- **Root Cause Confirmed:** Prior to deployment, all Section 36 & 37 changes were uncommitted locally while Vercel's latest production deployment (`restaurant-money-engine-2pl0lbj8e`) was 10 days old (commit `8f48909`) because GitHub auto-deploys (`vercel git connect`) were not connected to the Vercel project.
- **Serving & Caching Fixes Applied:**
  - Added `/dashboard` and `/app` rewrites + `Cache-Control: no-cache, must-revalidate` rules for HTML/CSS/JS in [`vercel.json`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/vercel.json) and [`backend/app.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/app.py).
  - Fixed undefined CSS variables (`--border` → `--border-color`, `--brand-dark` → `--bg-sidebar`) in [`frontend/css/style.css`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/css/style.css).
  - Fixed local non-5000 Flask port API base detection in [`frontend/js/api.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/api.js), [`frontend/js/customer-order.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/customer-order.js), and [`frontend/js/led.js`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/js/led.js) so same-origin requests comply with `connect-src 'self'`.
  - Added `'wasm-unsafe-eval'` and `worker-src 'self' blob:` to CSP in [`backend/app.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/backend/app.py) for browser-side Tesseract.js OCR compatibility.

### 38.2 Minimal Pizza Club Sargodha Footer Redesign

- **Simplified Footer Structure ([`frontend/index.html`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/index.html), [`frontend/order.html`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/order.html), [`frontend/css/style.css`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/css/style.css), [`frontend/css/order.css`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/frontend/css/order.css)):**
  - **Removed:** Long restaurant introduction paragraphs, duplicate dashboard/guest navigation columns, section headings (`Navigation`, `Visit & Contact`, `Platform Status`, `Quick Links`), repeated phone numbers, directory disclaimer text, and decorative tagline/clutter.
  - **Retained Only:**
    1. Pizza Club Sargodha logo (`assets/logo.png?v=3`) and brand name.
    2. Address (`Kachery Road, Near Circuit House, Awan Colony, Sargodha, Punjab, Pakistan`, linked cleanly to Google Maps directions).
    3. Essential contact number (`+92 300 1100755`, clickable `tel:+923001100755`).
    4. Clean inline SVG Facebook icon button (`https://www.facebook.com/profile.php?id=100057428110005`).
    5. Simple copyright line (`© 2026 Pizza Club Sargodha. All rights reserved.`).
  - **Styling & Cache Busting:** Centered minimal editorial layout (`.footer-minimal`, ~205px total desktop height, responsive column stack on mobile `<= 640px` with 44px touch targets) and cache-busted stylesheet links (`css/style.css?v=5`, `css/order.css?v=5`).

### 38.3 Verification Results

- **Python Test Suite** (`python -m unittest discover -s tests -p "test_*.py"`): **130/130 PASSED** (including updated minimal-footer assertions in [`tests/test_orders.py`](file:///c:/Users/Malik%20Asasa/Desktop/Restaurant%20money%20engine/tests/test_orders.py)).
- **Headless Chrome Viewport Verification (`320, 375, 425, 768, 1024, 1366, 1920px`):** `0px` horizontal overflow across Dashboard (`/`), Guest Menu (`/order.html`), and Live LED (`/led.html`); zero JS runtime exceptions; confirmed address, essential phone, SVG Facebook icon, copyright text, and complete removal of extra clutter.
