"""Brute-force protection for POST /auth/login.

After MAX_FAILURES wrong passwords for the same email inside WINDOW_SECONDS,
further attempts get 429 until the window passes. A successful login clears
the count. It lives at the login route because that is the only place an
attacker can guess passwords against this API.

Kept in memory: it resets when the server restarts and is per process. A
deployment with several servers would keep these counts in a shared store
such as Redis.
"""

import time
from collections.abc import Callable

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60


class LoginLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.clock = clock
        self.failures: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = self.clock() - WINDOW_SECONDS
        recent = [t for t in self.failures.get(key, []) if t > cutoff]
        self.failures[key] = recent
        return recent

    def retry_after(self, email: str) -> int | None:
        """Seconds until this email may try again, or None if it is not blocked."""
        recent = self._recent(email.lower())
        if len(recent) < MAX_FAILURES:
            return None
        return max(1, int(recent[0] + WINDOW_SECONDS - self.clock()))

    def record_failure(self, email: str) -> None:
        self._recent(email.lower()).append(self.clock())

    def reset(self, email: str) -> None:
        self.failures.pop(email.lower(), None)
