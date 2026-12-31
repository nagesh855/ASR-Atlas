from collections import defaultdict, deque
from time import monotonic

from fastapi import Request
from starlette.responses import JSONResponse


class GlobalRateLimitMiddleware:
    def __init__(self, app, *, limit: int = 120, window_seconds: int = 60) -> None:
        self.app = app
        self.limit = limit
        self.window_seconds = window_seconds
        self.requests: dict[str, deque[float]] = defaultdict(deque)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive=receive)
        forwarded = request.headers.get("x-forwarded-for")
        ip_address = (
            forwarded.split(",", 1)[0].strip()
            if forwarded
            else request.client.host if request.client else "unknown"
        )
        now = monotonic()
        window = self.requests[ip_address]
        while window and now - window[0] > self.window_seconds:
            window.popleft()
        if len(window) >= self.limit:
            response = JSONResponse(
                {"detail": "Rate limit exceeded"},
                status_code=429,
                headers={"Retry-After": str(self.window_seconds)},
            )
            await response(scope, receive, send)
            return
        window.append(now)
        await self.app(scope, receive, send)
