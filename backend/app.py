from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
from backend.config import Config, validate_production_config
from backend.middleware.tenant import TenantContextError
from backend.routes import register_routes

def create_app(config_class=Config):
    """Application factory for Restaurant Money Engine backend (Production & Gunicorn ready)."""
    # Refuse to start in production with a missing/insecure SECRET_KEY
    validate_production_config(config_class)

    frontend_dir = Config.ROOT_DIR / "frontend"

    app = Flask(
        __name__,
        static_folder=str(frontend_dir),
        static_url_path=""
    )
    app.config.from_object(config_class)
    # Enforce hard request payload size ceiling (5 MB) to mitigate upload/JSON memory DoS.
    # Note: Flask's default_config initializes MAX_CONTENT_LENGTH=None, so set explicitly.
    if not app.config.get("MAX_CONTENT_LENGTH"):
        app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

    @app.before_request
    def enforce_max_content_length():
        limit = app.config.get("MAX_CONTENT_LENGTH")
        if limit and request.content_length is not None and request.content_length > limit:
            return jsonify({
                "success": False,
                "error": "Request payload exceeds the 5 MB maximum limit.",
                "code": "PAYLOAD_TOO_LARGE"
            }), 413

    @app.errorhandler(413)
    def handle_payload_too_large(_exc):
        return jsonify({
            "success": False,
            "error": "Request payload exceeds the 5 MB maximum limit.",
            "code": "PAYLOAD_TOO_LARGE"
        }), 413

    # Fail closed if any route ever runs without a restaurant context
    @app.errorhandler(TenantContextError)
    def handle_tenant_context_error(_exc):
        return jsonify({
            "success": False,
            "error": "No restaurant context for this request.",
            "code": "FORBIDDEN_NO_RESTAURANT"
        }), 403

    # Configure CORS for frontend-backend communication with strict allow-list
    CORS(
        app,
        resources={r"/*": {"origins": Config.CORS_ORIGINS}},
        supports_credentials=True,
    )

    # Apply strict HTTP security headers
    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=(), payment=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; "
            "worker-src 'self' blob:; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "connect-src 'self' https://cdn.jsdelivr.net; "
            "font-src 'self' data:; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
        elif request.path in ("/", "/dashboard", "/app") or request.path.endswith((".html", ".css", ".js")):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    # Register API blueprints (/health, /api/v1/daily-financials, /api/v1/menu-matrix, /api/v1/menu, /api/v1/simulation)
    register_routes(app)

    # Root API metadata route
    @app.route("/", methods=["GET"])
    def root():
        # Check accept header: if browser requested HTML, serve dashboard, else JSON API
        if "text/html" in request.headers.get("Accept", ""):
            return send_from_directory(str(frontend_dir), "index.html")
        return jsonify({
            "name": "Restaurant Money Engine API",
            "version": "1.0.0",
            "status": "online",
            "environment": Config.ENV,
            "dashboard_ui": "/dashboard",
            "endpoints": [
                "/health",
                "/api/v1/daily-financials",
                "/api/v1/menu-matrix",
                "/api/v1/menu",
                "/api/v1/simulation/run"
            ]
        }), 200

    @app.route("/dashboard", methods=["GET"])
    @app.route("/app", methods=["GET"])
    def dashboard_ui():
        return send_from_directory(str(frontend_dir), "index.html")

    return app

app = create_app()

if __name__ == "__main__":
    print(f"🚀 Starting Restaurant Money Engine API on http://{Config.HOST}:{Config.PORT} (Debug={Config.DEBUG})")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
