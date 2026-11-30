"""Token-bucket rate limiter keyed by client identity."""
from __future__ import annotations

import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, per_minute: int = 60) -> None:
        self.capacity = per_minute
        self.refill_rate = per_minute / 60.0
        self._tokens: dict[str, float] = defaultdict(lambda: float(per_minute))
        self._last: dict[str, float] = defaultdict(time.monotonic)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        elapsed = now - self._last[key]
        self._last[key] = now
        self._tokens[key] = min(self.capacity, self._tokens[key] + elapsed * self.refill_rate)
        if self._tokens[key] >= 1:
            self._tokens[key] -= 1
            return True
        return False
