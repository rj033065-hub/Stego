"""Simple in‑memory rate‑limit middleware.

The middleware tracks request counts per client IP and per endpoint (path + method).
It respects the trusted proxy configuration by using the ASGI "client" address
unless a custom ``X-Forwarded-For`` header is explicitly allowed via the
``TRUSTED_PROXIES`` setting (not defined yet – defaults to empty list).

Configuration via settings:
- ``RATE_LIMIT_WINDOW_SECONDS`` – time window in seconds.
- ``RATE_LIMIT_MAX_REQUESTS`` – maximum allowed requests for a window.
- ``RATE_LIMIT_SENSITIVE_ENDPOINTS`` – list of path prefixes that are subject
  to rate limiting (defaults to the main steganography routes).

If a request exceeds the limit a ``HTTPException`` with status 429 is raised.
The ``Retry-After`` header is added to the response to inform the client when
the window resets.
"""

import time
from collections import defaultdict
from typing import Dict, Tuple

from fastapi import Request, HTTPException, status
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings

# By default we apply rate limiting only to the most sensitive routes.
DEFAULT_SENSITIVE_ENDPOINTS = [
    "/api/steganography/embed",
    "/api/steganography/extract",
    "/api/steganography/extract/download",
    "/api/analysis",  # placeholder for AI analysis endpoint if any
]

# Allow user to override via environment variable (comma‑separated list).
if isinstance(settings.__dict__.get("RATE_LIMIT_SENSITIVE_ENDPOINTS"), str):
    SENSITIVE_ENDPOINTS = [e.strip() for e in settings.RATE_LIMIT_SENSITIVE_ENDPOINTS.split(",") if e.strip()]
else:
    SENSITIVE_ENDPOINTS = getattr(settings, "RATE_LIMIT_SENSITIVE_ENDPOINTS", DEFAULT_SENSITIVE_ENDPOINTS)


class RateLimitMiddleware:
    """Per‑IP, per‑endpoint rate limiting.

    Stores a simple counter in a dict keyed by ``(ip, path, method)`` with the
    timestamp of the first request in the current window. Entries older than the
    window are discarded on each request.
    """

    _counters: Dict[Tuple[str, str, str], Tuple[int, int]] = defaultdict(lambda: (0, 0))
    # (request_count, window_start_timestamp)

    def __init__(self, app: ASGIApp):
        self.app = app

    @staticmethod
    def _client_ip(request: Request) -> str:
        # ``request.client`` is a tuple (host, port)
        ip = request.client.host if request.client else "unknown"
        # Do NOT trust arbitrary X-Forwarded-For – only use if configured.
        # (No TRUSTED_PROXIES setting currently, so we ignore the header.)
        return ip

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        path = request.url.path
        method = request.method.upper()

        # Apply only to sensitive endpoints (prefix match)
        if any(path.startswith(p) for p in SENSITIVE_ENDPOINTS):
            ip = self._client_ip(request)
            key = (ip, path, method)
            now = int(time.time())
            count, window_start = self._counters[key]
            # If window expired, reset
            if now - window_start >= settings.RATE_LIMIT_WINDOW_SECONDS:
                count = 0
                window_start = now
            count += 1
            self._counters[key] = (count, window_start)
            if count > settings.RATE_LIMIT_MAX_REQUESTS:
                retry_after = settings.RATE_LIMIT_WINDOW_SECONDS - (now - window_start)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Try again later.",
                    headers={"Retry-After": str(max(retry_after, 1))},
                )
        await self.app(scope, receive, send)

