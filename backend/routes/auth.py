import logging
import re
from flask import Blueprint, request, jsonify, g, make_response
from supabase import Client

from backend.config import Config
from backend.middleware.auth import (
    require_auth,
    require_roles,
    SESSION_COOKIE_NAME,
    ALL_AUTHENTICATED_ROLES,
    ROLE_PLATFORM_ADMIN,
)
from backend.middleware.errors import database_error_response
from backend.middleware.rate_limit import (
    get_client_ip,
    login_ip_limiter,
    login_account_limiter,
    signup_ip_limiter,
    reset_ip_limiter,
    rate_limit_response,
)
from backend.middleware.tenant import current_restaurant_id
from backend.services.supabase_client import supabase, create_auth_client, restore_service_role_auth

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

ALLOWED_CURRENCIES = {"PKR", "USD", "GBP", "EUR", "AED", "SAR", "CAD", "AUD"}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _bad_request(message):
    return jsonify({"success": False, "error": message, "code": "BAD_REQUEST"}), 400


def _validate_strong_password(password: str) -> str | None:
    if len(password) < 8:
        return "Password must be at least 8 characters and include letters and numbers"
    if len(password) > 128:
        return "Password must be at most 128 characters"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must include at least one letter and one number"
    return None


def _is_secure_cookie() -> bool:
    return Config.ENV == "production" or request.is_secure


def _attach_session_cookie(response, access_token: str):
    response.set_cookie(
        SESSION_COOKIE_NAME,
        access_token,
        httponly=True,
        secure=_is_secure_cookie(),
        samesite="Lax",
        path="/",
        max_age=3600,
    )
    return response


def _clear_session_cookie(response):
    response.set_cookie(
        SESSION_COOKIE_NAME,
        "",
        httponly=True,
        secure=_is_secure_cookie(),
        samesite="Lax",
        path="/",
        max_age=0,
        expires=0,
    )
    return response


def _sign_in_with_password_isolated(email: str, password: str):
    """
    Authenticate with Supabase Auth using an isolated ephemeral client in runtime
    so the global service-role `supabase` singleton is never mutated across threads.
    Falls back to the injected object when `supabase` is mocked in unit tests.
    """
    if isinstance(supabase, Client):
        ephemeral = create_auth_client()
        return ephemeral.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
    try:
        return supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
    finally:
        restore_service_role_auth(supabase)


@auth_bp.route("/signup", methods=["POST"])
def signup():
    """
    POST /api/v1/auth/signup
    Rate-limited tenant registration. Creates a Supabase Auth user, provisions a
    tenant restaurant and owner profile (NEVER trusting role/restaurant_id from payload),
    and returns an authenticated session + HttpOnly cookie.
    """
    client_ip = get_client_ip()
    limited, retry_after = signup_ip_limiter.hit(client_ip)
    if limited:
        return rate_limit_response(retry_after, "Too many signup attempts. Please try again later.")

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _bad_request("Request body must be a JSON object")

    email = str(payload.get("email") or "").strip().lower()
    password = str(payload.get("password") or "")
    restaurant_name = " ".join(str(payload.get("restaurant_name") or "").split())
    currency = str(payload.get("currency") or "USD").strip().upper() or "USD"

    if not email or len(email) > 254 or not _EMAIL_RE.match(email):
        return _bad_request("A valid email address is required")

    pw_err = _validate_strong_password(password)
    if pw_err:
        return _bad_request(pw_err)

    if not restaurant_name or len(restaurant_name) > 200:
        return _bad_request("Restaurant name is required (max 200 characters)")

    if currency not in ALLOWED_CURRENCIES:
        return _bad_request(f"Unsupported currency. Allowed: {', '.join(sorted(ALLOWED_CURRENCIES))}")

    created_user_id = None
    created_restaurant_id = None

    try:
        # 1. Create Supabase Auth user (password hashed server-side by Supabase GoTrue)
        try:
            user_res = supabase.auth.admin.create_user({
                "email": email,
                "password": password,
                "email_confirm": True
            })
        except Exception as exc:
            msg = str(exc)
            if "already" in msg.lower() or "exists" in msg.lower() or "registered" in msg.lower():
                return jsonify({
                    "success": False,
                    "error": "An account with this email already exists",
                    "code": "EMAIL_EXISTS"
                }), 409
            logger.error("Supabase user creation failed: %s", type(exc).__name__)
            return jsonify({
                "success": False,
                "error": "Unable to create user account",
                "code": "SIGNUP_FAILED"
            }), 400

        user_obj = getattr(user_res, "user", None)
        created_user_id = str(getattr(user_obj, "id", "") or "")
        if not created_user_id:
            return jsonify({
                "success": False,
                "error": "Unable to provision user account",
                "code": "SIGNUP_FAILED"
            }), 500

        # 2. Provision tenant restaurant
        rest_res = (
            supabase.table("restaurants")
            .insert({"name": restaurant_name, "currency": currency})
            .execute()
        )
        if not rest_res or not rest_res.data:
            raise RuntimeError("Restaurant provisioning returned no rows")

        restaurant_row = rest_res.data[0]
        created_restaurant_id = restaurant_row["id"]

        # 3. Create owner profile linking user -> restaurant (role hardcoded to 'owner', never client-supplied)
        prof_res = (
            supabase.table("profiles")
            .insert({
                "id": created_user_id,
                "restaurant_id": created_restaurant_id,
                "role": "owner"
            })
            .execute()
        )
        if not prof_res or not prof_res.data:
            raise RuntimeError("Profile provisioning returned no rows")

        # 4. Issue session JWT via isolated auth client
        sign_in_res = _sign_in_with_password_isolated(email, password)

        session = getattr(sign_in_res, "session", None)
        access_token = getattr(session, "access_token", None)
        if not access_token:
            raise RuntimeError("Session token was not returned after signup")

        resp = make_response(jsonify({
            "success": True,
            "access_token": access_token,
            "user": {
                "id": created_user_id,
                "email": email,
                "role": "owner"
            },
            "restaurant": {
                "id": created_restaurant_id,
                "name": restaurant_row.get("name", restaurant_name),
                "currency": restaurant_row.get("currency", currency)
            }
        }), 201)
        return _attach_session_cookie(resp, access_token)

    except Exception as exc:
        restore_service_role_auth(supabase)
        # Rollback partial tenant state on failure
        if created_restaurant_id:
            try:
                supabase.table("restaurants").delete().eq("id", created_restaurant_id).execute()
            except Exception:
                logger.exception("Failed to roll back restaurant %s", created_restaurant_id)
        if created_user_id:
            try:
                supabase.auth.admin.delete_user(created_user_id)
            except Exception:
                logger.exception("Failed to roll back user %s", created_user_id)
        return database_error_response(exc, "account signup provisioning")


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    POST /api/v1/auth/login
    Brute-force protected login. Validates credentials via isolated Supabase Auth client,
    resolves tenant profile from DB, and sets HttpOnly session cookie.
    """
    client_ip = get_client_ip()
    ip_limited, ip_retry = login_ip_limiter.hit(client_ip)
    if ip_limited:
        return rate_limit_response(ip_retry, "Too many login attempts from this network. Please wait before retrying.")

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _bad_request("Request body must be a JSON object")

    raw_identifier = str(payload.get("email") or payload.get("username") or "").strip().lower()
    email = raw_identifier if "@" in raw_identifier else (f"{raw_identifier}@kitchen.restaurant.local" if raw_identifier else "")
    password = str(payload.get("password") or "")

    if not email or not password:
        return _bad_request("Username/email and password are required")

    acct_limited, acct_retry = login_account_limiter.is_limited(email)
    if acct_limited:
        return rate_limit_response(
            acct_retry,
            "Account temporarily locked due to repeated failed login attempts. Try again later.",
        )

    try:
        sign_in_res = _sign_in_with_password_isolated(email, password)
    except Exception:
        login_account_limiter.record_failure(email)
        return jsonify({
            "success": False,
            "error": "Invalid email or password",
            "code": "INVALID_CREDENTIALS"
        }), 401

    session = getattr(sign_in_res, "session", None)
    user_obj = getattr(sign_in_res, "user", None)
    access_token = getattr(session, "access_token", None)
    user_id = str(getattr(user_obj, "id", "") or "")

    if not access_token or not user_id:
        login_account_limiter.record_failure(email)
        return jsonify({
            "success": False,
            "error": "Invalid email or password",
            "code": "INVALID_CREDENTIALS"
        }), 401

    # Clear failed-login lockout counter on valid authentication
    login_account_limiter.reset(email)

    try:
        prof_res = (
            supabase.table("profiles")
            .select("restaurant_id, role")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        return database_error_response(exc, "login profile lookup")

    rows = prof_res.data if prof_res and isinstance(prof_res.data, list) else []
    if not rows:
        return jsonify({
            "success": False,
            "error": "User profile not found",
            "code": "PROFILE_NOT_FOUND"
        }), 403

    profile = rows[0]
    role = str(profile.get("role") or "member").strip().lower()
    restaurant_id = profile.get("restaurant_id")
    if not restaurant_id and role != ROLE_PLATFORM_ADMIN:
        return jsonify({
            "success": False,
            "error": "No restaurant assigned to user profile",
            "code": "RESTAURANT_NOT_ASSIGNED"
        }), 403

    restaurant_data = None
    if restaurant_id:
        restaurant_data = {"id": restaurant_id, "name": "Restaurant", "currency": "USD"}
        try:
            rest_res = (
                supabase.table("restaurants")
                .select("id, name, currency")
                .eq("id", restaurant_id)
                .limit(1)
                .execute()
            )
            if rest_res and rest_res.data:
                restaurant_data = rest_res.data[0]
        except Exception as exc:
            return database_error_response(exc, "login restaurant lookup")

    resp = make_response(jsonify({
        "success": True,
        "access_token": access_token,
        "user": {
            "id": user_id,
            "email": getattr(user_obj, "email", email) or email,
            "role": role
        },
        "restaurant": restaurant_data
    }), 200)
    return _attach_session_cookie(resp, access_token)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """
    POST /api/v1/auth/logout
    Best-effort server-side Supabase session revocation + clears HttpOnly session cookie.
    """
    token = None
    auth_header = request.headers.get("Authorization") or ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    if not token:
        token = (request.cookies.get(SESSION_COOKIE_NAME) or "").strip()

    if token:
        try:
            if hasattr(supabase.auth, "admin") and hasattr(supabase.auth.admin, "sign_out"):
                supabase.auth.admin.sign_out(token)
        except Exception:
            logger.info("Best-effort token revocation skipped/failed on logout")

    resp = make_response(jsonify({"success": True, "message": "Signed out successfully"}), 200)
    return _clear_session_cookie(resp)


@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():
    """
    POST /api/v1/auth/forgot-password
    Rate-limited password reset trigger via Supabase GoTrue. Always returns a generic
    200 response to prevent user email enumeration.
    """
    client_ip = get_client_ip()
    limited, retry_after = reset_ip_limiter.hit(client_ip)
    if limited:
        return rate_limit_response(retry_after, "Too many password reset requests. Please try again later.")

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _bad_request("Request body must be a JSON object")

    email = str(payload.get("email") or "").strip().lower()
    if not email or len(email) > 254 or not _EMAIL_RE.match(email):
        return _bad_request("A valid email address is required")

    try:
        if isinstance(supabase, Client):
            ephemeral = create_auth_client()
            ephemeral.auth.reset_password_for_email(email)
        elif hasattr(supabase.auth, "reset_password_for_email"):
            supabase.auth.reset_password_for_email(email)
    except Exception as exc:
        # Log internally only; never reveal whether the email exists
        logger.info("Password reset request completed with provider notice: %s", type(exc).__name__)

    return jsonify({
        "success": True,
        "message": "If an account exists for that email, a password reset link has been sent."
    }), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
@require_roles(*ALL_AUTHENTICATED_ROLES)
def get_current_session():
    """
    GET /api/v1/auth/me
    Returns the authenticated user's profile and active restaurant details.
    """
    restaurant_id = current_restaurant_id()
    user_obj = getattr(g, "user", None)
    user_id = str(getattr(user_obj, "id", "") or "")
    user_email = getattr(user_obj, "email", None) or (
        user_obj.get("email") if isinstance(user_obj, dict) else ""
    )

    restaurant_data = {"id": restaurant_id, "name": "Restaurant", "currency": "USD"}
    try:
        rest_res = (
            supabase.table("restaurants")
            .select("id, name, currency")
            .eq("id", restaurant_id)
            .limit(1)
            .execute()
        )
        if rest_res and rest_res.data:
            restaurant_data = rest_res.data[0]
    except Exception as exc:
        return database_error_response(exc, "current restaurant lookup")

    return jsonify({
        "success": True,
        "user": {
            "id": user_id,
            "email": user_email or "",
            "role": getattr(g, "role", "member")
        },
        "restaurant": restaurant_data
    }), 200
