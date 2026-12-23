"""A tiny rate limiter.

The chat endpoint is public, and every message costs the client a little money on
their Gemini account. This stops one person (one IP address) from sending hundreds
of messages. It keeps counts in memory, which is fine for a single small server.
"""

import time
from collections import defaultdict, deque
from threading import Lock


class RateLimiter:
    def __init__(self, max_requests: int, per_seconds: int):
        self.max_requests = max_requests
        self.per_seconds = per_seconds
        self._hits = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.per_seconds:
                hits.popleft()  # forget requests older than the time window
            if len(hits) >= self.max_requests:
                return False
            hits.append(now)
            return True
