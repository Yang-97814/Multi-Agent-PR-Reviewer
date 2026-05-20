"""API middleware for rate limiting and caching."""
import time
from typing import Optional, Callable
from functools import wraps
from collections import defaultdict
import hashlib


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests = defaultdict(list)
        self.window = 60  # seconds

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed for given key."""
        now = time.time()
        self._cleanup(now)

        request_times = self.requests[key]
        if len(request_times) >= self.requests_per_minute:
            return False

        request_times.append(now)
        return True

    def _cleanup(self, now: float):
        """Remove old request timestamps."""
        cutoff = now - self.window
        for key in list(self.requests.keys()):
            self.requests[key] = [
                t for t in self.requests[key] if t > cutoff
            ]
            if not self.requests[key]:
                del self.requests[key]

    def get_remaining(self, key: str) -> int:
        """Get remaining requests for key."""
        self._cleanup(time.time())
        return max(0, self.requests_per_minute - len(self.requests[key]))


class ResponseCache:
    """Simple in-memory response cache."""

    def __init__(self, ttl: int = 300):
        self.cache = {}
        self.ttl = ttl

    def get(self, key: str) -> Optional[dict]:
        """Get cached response if exists and not expired."""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry["timestamp"] < self.ttl:
                return entry["data"]
            else:
                del self.cache[key]
        return None

    def set(self, key: str, data: dict):
        """Cache response with timestamp."""
        self.cache[key] = {
            "data": data,
            "timestamp": time.time()
        }

    def invalidate(self, key: str):
        """Invalidate specific cache entry."""
        if key in self.cache:
            del self.cache[key]

    def clear(self):
        """Clear all cache."""
        self.cache.clear()


def generate_cache_key(endpoint: str, params: dict) -> str:
    """Generate cache key from endpoint and params."""
    content = "{}-{}".format(
        endpoint,
        "-".join("{}={}".format(k, v) for k, v in sorted(params.items()))
    )
    return hashlib.md5(content.encode()).hexdigest()


# Global instances
rate_limiter = RateLimiter(requests_per_minute=60)
response_cache = ResponseCache(ttl=300)
