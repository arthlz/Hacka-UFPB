"""Rate limit em memória para um processo único de demo."""

from collections import defaultdict, deque
from time import monotonic


class RateLimiter:
    def __init__(self, window_s: int = 60):
        self.window_s = window_s
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int) -> bool:
        now = monotonic()
        bucket = self._hits[key]
        while bucket and now - bucket[0] >= self.window_s:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def reset(self):
        self._hits.clear()
