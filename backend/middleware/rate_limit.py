"""
Thread-safe in-memory sliding-window rate limiter & client IP extractor.

Note: In serverless (Vercel) or multi-worker deployments, process-local limiters act
as an application-layer deterrent and should be paired with edge/WAF or Redis rate
limiting for globally synchronized enforcement.
"""
import threading
import time
from collections import defaultdict, deque
from flask import jsonify, request


def get_client_ip() -> str:
    """
    Extract client IP preferring platform-managed single-value headers over raw
    multi-hop X-Forwarded-For chains.
    """
    for header in ("X-Vercel-Forwarded-For", "CF-Connecting-IP", "X-Real-IP"):
        val = (request.headers.get(header) or "").strip()
        if val:
            return val.split(",")[0].strip() or "unknown"
    forwarded = (request.headers.get("X-Forwarded-For") or "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip() or "unknown"
    return request.remote_addr or "unknown"


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window counter supporting check, hit, and reset."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, window: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while window and window[0] <= cutoff:
            window.popleft()

    def is_limited(self, key: str) -> tuple[bool, int]:
        """Check whether key has reached the limit without recording a new hit."""
        now = time.monotonic()
        with self._lock:
            window = self._hits[key]
            self._prune(window, now)
            if len(window) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - window[0])))
                return True, retry_after
            return False, 0

    def hit(self, key: str) -> tuple[bool, int]:
        """Record an event and return (limited, retry_after_seconds)."""
        now = time.monotonic()
        with self._lock:
            window = self._hits[key]
            self._prune(window, now)
            if len(window) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - window[0])))
                return True, retry_after
            window.append(now)
            return False, 0

    def record_failure(self, key: str) -> None:
        """Record a failed attempt (used for account brute-force lockout)."""
        now = time.monotonic()
        with self._lock:
            window = self._hits[key]
            self._prune(window, now)
            window.append(now)

    def reset(self, key: str | None = None) -> None:
        """Clear rate-limit history for a key (or all keys if key is None)."""
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)


def rate_limit_response(retry_after: int, message: str = "Too many requests. Please try again later."):
    resp = jsonify({
        "success": False,
        "error": message,
        "code": "RATE_LIMITED",
        "retry_after_seconds": retry_after,
    })
    resp.status_code = 429
    resp.headers["Retry-After"] = str(max(1, int(retry_after)))
    return resp


# Shared limiters
login_ip_limiter = SlidingWindowRateLimiter(max_requests=15, window_seconds=900)        # 15 / 15 min per IP
login_account_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=900)    # 5 failed logins / 15 min per account
signup_ip_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=3600)       # 5 signups / hour per IP
reset_ip_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=900)         # 5 reset requests / 15 min per IP
