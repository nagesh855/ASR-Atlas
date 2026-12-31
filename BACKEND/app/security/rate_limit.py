from collections import defaultdict, deque
from time import monotonic

from app.config import get_settings


class LoginRateLimiter:
    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)

    def check(self, ip_address: str, identifier: str) -> bool:
        key = f"{ip_address}:{identifier.strip().lower()}"
        now = monotonic()
        window = self._attempts[key]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= get_settings().login_rate_limit_per_minute:
            return False
        window.append(now)
        return True


login_rate_limiter = LoginRateLimiter()
