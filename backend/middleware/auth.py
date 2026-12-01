from functools import wraps
import re
import time
from urllib.parse import urlparse

import jwt
from flask import request, jsonify, g, current_app

from backend.config import Config
from backend.services.supabase_client import supabase
from backend.middleware.errors import database_error_response, is_connectivity_error

# Canonical SaaS Role Hierarchy
ROLE_PLATFORM_ADMIN = "platform_admin"
ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_MANAGER = "manager"
ROLE_CASHIER = "cashier"
ROLE_MEMBER = "member"

ALL_TENANT_ROLES = (ROLE_OWNER, ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER, ROLE_MEMBER)
MANAGEMENT_ROLES = (ROLE_OWNER, ROLE_ADMIN, ROLE_MANAGER)
OPERATIONS_ROLES = (ROLE_OWNER, ROLE_ADMIN, ROLE_MANAGER, ROLE_CASHIER, ROLE_MEMBER)
ALL_AUTHENTICATED_ROLES = (ROLE_PLATFORM_ADMIN,) + ALL_TENANT_ROLES

SESSION_COOKIE_NAME = "rme_session"
_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _unauthorized(message, code="UNAUTHORIZED"):
    return jsonify({
        "success": False,
        "error": message,
        "code": code
    }), 401


def _forbidden(message, code):
    return jsonify({
        "success": False,
        "error": message,
        "code": code
    }), 403


def _first_row(data):
    """Normalize a PostgREST result into a single dict row (or None)."""
    if isinstance(data, list):
        return data[0] if data and isinstance(data[0], dict) else None
    if isinstance(data, dict):
        return data
    return None


def _is_origin_allowed(origin_or_referer: str) -> bool:
    """Validate that a cookie-authenticated request Origin/Referer matches our host or CORS allow-list."""
    if not origin_or_referer:
        return False
    parsed = urlparse(origin_or_referer)
    if not parsed.scheme or not parsed.netloc:
        return False
    normalized_origin = f"{parsed.scheme}://{parsed.netloc}".lower()

    host_parsed = urlparse(request.host_url)
    same_origin = f"{host_parsed.scheme}://{host_parsed.netloc}".lower()
    if normalized_origin == same_origin:
        return True

    for allowed in Config.CORS_ORIGINS:
        if not isinstance(allowed, str):
            continue
        if allowed.startswith("^") or ".*" in allowed or "\\" in allowed:
            try:
                if re.fullmatch(allowed, normalized_origin, re.IGNORECASE):
                    return True
            except re.error:
                continue
        elif normalized_origin == allowed.rstrip("/").lower():
            return True
    return False


def _validate_jwt_claims(token: str):
    """
    Pre-validate standard JWT structure and claims (alg, exp, aud, iss) before
    delegating cryptographic signature verification to Supabase Auth.

    Returns None if valid (or opaque non-JWT token handled by Supabase), or a
    Flask (response, 401) tuple on manipulation/expiry/claim mismatch.
    """
    segments = token.split(".")
    if len(segments) != 3:
        # Allow opaque test tokens to pass through to supabase.auth.get_user(token)
        # (which rejects malformed strings in production).
        return None

    try:
        header = jwt.get_unverified_header(token)
    except Exception:
        return _unauthorized("Invalid or malformed token")

    alg = str(header.get("alg") or "").strip().upper()
    if not alg or alg == "NONE":
        return _unauthorized("Unsupported token signature algorithm", "INVALID_TOKEN")

    try:
        claims = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_exp": False,
                "verify_aud": False,
                "verify_iss": False,
            },
        )
    except Exception:
        return _unauthorized("Invalid or malformed token")

    # 1. Expiry check
    exp = claims.get("exp")
    if exp is not None:
        try:
            if float(exp) <= time.time():
                return _unauthorized("Session token has expired", "TOKEN_EXPIRED")
        except (TypeError, ValueError):
            return _unauthorized("Invalid token expiry claim", "INVALID_TOKEN")

    # 2. Audience check (Supabase Auth JWTs carry aud="authenticated")
    aud = claims.get("aud")
    if aud is not None:
        aud_values = aud if isinstance(aud, list) else [aud]
        if "authenticated" not in [str(a) for a in aud_values]:
            return _unauthorized("Invalid token audience", "INVALID_TOKEN_AUDIENCE")

    # 3. Issuer check when SUPABASE_URL is configured
    iss = claims.get("iss")
    configured_url = (Config.SUPABASE_URL or "").strip().rstrip("/")
    if iss and configured_url and "placeholder" not in configured_url and "your-project-id" not in configured_url:
        if not str(iss).rstrip("/").startswith(configured_url):
            return _unauthorized("Invalid token issuer", "INVALID_TOKEN_ISSUER")

    return None


def _extract_token():
    """
    Extract JWT from Authorization: Bearer header first, falling back to HttpOnly
    rme_session cookie. Returns (token, via_cookie, error_response).
    """
    auth_header = request.headers.get("Authorization")
    if auth_header:
        parts = auth_header.split(" ")
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None, False, _unauthorized("Invalid Authorization header format. Expected 'Bearer <token>'")
        token = parts[1].strip()
        if not token:
            return None, False, _unauthorized("Bearer token is empty")
        return token, False, None

    cookie_token = (request.cookies.get(SESSION_COOKIE_NAME) or "").strip()
    if cookie_token:
        return cookie_token, True, None

    return None, False, _unauthorized("Missing Authorization header")


def _authenticate_request(require_restaurant: bool = True):
    """
    Core authentication + tenant resolution routine shared by @require_auth and
    @require_platform_admin. Returns None on success (populating flask.g) or an
    error response tuple on failure.
    """
    token, via_cookie, err_resp = _extract_token()
    if err_resp is not None:
        return err_resp

    # CSRF protection for cookie-authenticated state-changing requests
    if via_cookie and request.method.upper() in _MUTATING_METHODS:
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if not _is_origin_allowed(origin):
            return _forbidden("Cross-site request rejected (invalid Origin).", "CSRF_ORIGIN_MISMATCH")

    # Pre-validate JWT structure, alg != none, expiry, aud, and iss
    claim_err = _validate_jwt_claims(token)
    if claim_err is not None:
        return claim_err

    # Cryptographically verify token with Supabase Auth
    try:
        auth_response = supabase.auth.get_user(token)
    except Exception as exc:
        if is_connectivity_error(exc):
            current_app.logger.error("Auth service unreachable", exc_info=exc)
            return jsonify({
                "success": False,
                "error": "Authentication service is temporarily unavailable.",
                "code": "AUTH_SERVICE_UNAVAILABLE"
            }), 503
        current_app.logger.info("Token verification failed: %s", type(exc).__name__)
        return _unauthorized("Invalid or expired token")

    user = getattr(auth_response, "user", None) if auth_response else None
    user_id = getattr(user, "id", None) if user else None
    if not user or not user_id:
        return _unauthorized("Invalid or expired token")

    # Resolve profile & role from database (NEVER trusted from client headers/payloads)
    try:
        profile_res = (
            supabase.table("profiles")
            .select("restaurant_id, role")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        return database_error_response(exc, "profile lookup")

    row = _first_row(profile_res.data if profile_res else None)
    if row is None:
        return _forbidden("No profile exists for this account.", "PROFILE_NOT_FOUND")

    raw_restaurant_id = row.get("restaurant_id")
    restaurant_id = str(raw_restaurant_id).strip() if raw_restaurant_id is not None else ""
    role = str(row.get("role") or ROLE_MEMBER).strip().lower()

    if require_restaurant and not restaurant_id:
        return _forbidden("This account is not assigned to a restaurant.", "RESTAURANT_NOT_ASSIGNED")

    g.user = user
    g.restaurant_id = restaurant_id or None
    g.role = role
    g.auth_token = token
    g.auth_via_cookie = via_cookie
    return None


def require_auth(f):
    """
    Decorator for multi-tenant authenticated routes. Fails closed.
    - Extracts Bearer JWT (or HttpOnly rme_session cookie with CSRF Origin check).
    - Validates JWT claims (alg, exp, aud, iss) and verifies signature with Supabase Auth.
    - Resolves `profiles.restaurant_id` and `profiles.role` from DB.
    - Sets g.user, g.restaurant_id, g.role.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        err = _authenticate_request(require_restaurant=True)
        if err is not None:
            return err
        return f(*args, **kwargs)

    return decorated_function


def require_roles(*allowed_roles):
    """
    Deny-by-default Role-Based Access Control (RBAC) decorator.
    Must be stacked BELOW @require_auth.
    Fails closed with 403 INSUFFICIENT_ROLE if g.role is not explicitly allowed.
    """
    normalized = {str(r).strip().lower() for r in allowed_roles if r}

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            role = str(getattr(g, "role", "") or "").strip().lower()
            if not role or role not in normalized:
                return _forbidden(
                    "Your account role does not have permission for this action.",
                    "INSUFFICIENT_ROLE",
                )
            return f(*args, **kwargs)

        return wrapped

    return decorator


def require_platform_admin(f):
    """
    Decorator for Platform Admin-only routes. Enforces authentication and strictly
    requires profiles.role == 'platform_admin' (fails closed with 403 for all tenant roles).
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        err = _authenticate_request(require_restaurant=False)
        if err is not None:
            return err
        if getattr(g, "role", "") != ROLE_PLATFORM_ADMIN:
            return _forbidden("Platform administrator access is required.", "PLATFORM_ADMIN_REQUIRED")
        return f(*args, **kwargs)

    return decorated_function
