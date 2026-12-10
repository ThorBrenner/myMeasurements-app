"""In-memory request limits.

Counters live in the process, so they suit a single server instance. Running
several instances needs a shared store (for example Redis).
"""

import math
import threading
import time
from collections import deque

from fastapi import Depends, HTTPException, Request

from app.core.auth import get_current_user
from app.core.config import settings
from app.models.user import User


class RateLimiter:
    """Sliding-window limit of requests per key.

    Parameters
    ----------
    limit : int
        Requests allowed inside the window.
    window : float
        Window length in seconds.
    """

    def __init__(self, limit: int, window: float):
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._next_cleanup = 0.0

    def check(self, key: str) -> None:
        """Count one request for ``key``.

        Raises
        ------
        HTTPException
            429 with ``Retry-After`` when the key is over the limit. Refused
            requests are not counted, so waiting is enough to recover.
        """
        if not settings.RATE_LIMIT_ENABLED:
            return
        now = time.monotonic()
        with self._lock:
            self._forget_idle_keys(now)
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                wait = math.ceil(hits[0] + self.window - now)
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many requests. Try again in {wait} seconds.",
                    headers={"Retry-After": str(wait)},
                )
            hits.append(now)

    def reset(self) -> None:
        """Drop every counter."""
        with self._lock:
            self._hits.clear()

    def _forget_idle_keys(self, now: float) -> None:
        """Bound memory by dropping keys with no request inside the window."""
        if now < self._next_cleanup:
            return
        self._next_cleanup = now + self.window
        for key in [k for k, h in self._hits.items() if not h or h[-1] <= now - self.window]:
            del self._hits[key]


login_limiter = RateLimiter(limit=10, window=60)
register_limiter = RateLimiter(limit=10, window=3600)
upload_limiter = RateLimiter(limit=20, window=3600)
delete_account_limiter = RateLimiter(limit=5, window=60)

ALL_LIMITERS = (login_limiter, register_limiter, upload_limiter, delete_account_limiter)


def _client_ip(request: Request) -> str:
    # The socket address only: X-Forwarded-For can be forged by the client.
    return request.client.host if request.client else "unknown"


def limit_login(request: Request) -> None:
    """Limit login attempts per client address."""
    login_limiter.check(_client_ip(request))


def limit_register(request: Request) -> None:
    """Limit account creation per client address."""
    register_limiter.check(_client_ip(request))


def limit_upload(current_user: User = Depends(get_current_user)) -> None:
    """Limit photo analyses per user."""
    upload_limiter.check(current_user.id)


def limit_delete_account(current_user: User = Depends(get_current_user)) -> None:
    """Limit password guesses on account deletion per user."""
    delete_account_limiter.check(current_user.id)
