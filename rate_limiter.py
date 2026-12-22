"""Sliding-window rate limiter: one deque of accepted timestamps per user."""
import threading
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, limit=5, window=60):
        self.limit, self.window = limit, window
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, user_id, now_ts):
        """now_ts must not go backwards for a user. Window is (now-60, now]."""
        with self.lock:
            q = self.hits[user_id]
            while q and q[0] <= now_ts - self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now_ts)
            return True
