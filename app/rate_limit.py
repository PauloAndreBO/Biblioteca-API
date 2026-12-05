import math
import time
from collections import defaultdict
from threading import Lock

from app.config import settings


class LoginRateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def _recent_failures(self, key: str) -> list[float]:
        cutoff = self._clock() - self.window_seconds
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def retry_after(self, key: str) -> int:
        """Segundos até poder tentar de novo. 0 significa liberado."""
        with self._lock:
            recent = self._recent_failures(key)
            if len(recent) < self.max_attempts:
                return 0
            return max(1, math.ceil(recent[0] + self.window_seconds - self._clock()))

    def register_failure(self, key: str) -> None:
        with self._lock:
            self._failures[key].append(self._clock())

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()


login_limiter = LoginRateLimiter(
    settings.login_max_attempts, settings.login_window_seconds
)