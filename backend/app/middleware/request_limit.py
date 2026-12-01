"""Middleware to enforce a maximum request size.

If the ``Content-Length`` header exceeds ``settings.MAX_REQUEST_SIZE`` the request
is rejected with HTTP 413 (Payload Too Large) before any body is read.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from app.core.config import settings


class RequestSizeLimitMiddleware:
    """FastAPI ASGI middleware that limits request payload size.

    It inspects the ``Content-Length`` header; if missing, the request proceeds –
    FastAPI will stream the body and the underlying server will enforce its own
    limits. This approach avoids loading the entire request into memory.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                length = int(content_length)
            except ValueError:
                length = 0
            if length > settings.MAX_REQUEST_SIZE:
                return await self._respond_too_large(scope, receive, send)

        received = 0
        too_large = False

        async def limited_receive():
            nonlocal received, too_large
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > settings.MAX_REQUEST_SIZE:
                    too_large = True
                    await self._respond_too_large(scope, receive, send)
                    return {"type": "http.disconnect"}
            return message

        async def limited_send(message):
            if too_large:
                return
            await send(message)

        await self.app(scope, limited_receive, limited_send)

    async def _respond_too_large(self, scope: Scope, receive: Receive, send: Send) -> None:
        response = JSONResponse(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            content={"detail": "Request payload exceeds the allowed size."},
        )
        await response(scope, receive, send)

