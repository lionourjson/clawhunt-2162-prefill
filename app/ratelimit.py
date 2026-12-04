import os
from collections import defaultdict, deque
from threading import Lock
from time import time

class InMemoryRateLimiter:
    """Process-local limiter for tests and local runs."""
    def __init__(self):
        self._events = defaultdict(deque)
        self._lock = Lock()

    def allow(self, user_id: str, now: float | None = None) -> bool:
        instant = time() if now is None else now
        with self._lock:
            events = self._events[str(user_id)]
            while events and instant - events[0] >= 86400:
                events.popleft()
            if sum(instant - event < 60 for event in events) >= 3 or len(events) >= 20:
                return False
            events.append(instant)
            return True

class RedisRateLimiter:
    """Atomic per-user minute/day windows shared across application workers."""
    _SCRIPT = """
local minute = redis.call('INCR', KEYS[1])
if minute == 1 then redis.call('EXPIRE', KEYS[1], 60) end
local day = redis.call('INCR', KEYS[2])
if day == 1 then redis.call('EXPIRE', KEYS[2], 86400) end
if minute > 3 or day > 20 then return 0 end
return 1
"""
    def __init__(self, url: str):
        from redis import Redis
        self.client = Redis.from_url(url, decode_responses=True)

    def allow(self, user_id: str, now: float | None = None) -> bool:
        minute = int(time() if now is None else now) // 60
        day = int(time() if now is None else now) // 86400
        result = self.client.eval(self._SCRIPT, 2,
            f"prefill:minute:{user_id}:{minute}", f"prefill:day:{user_id}:{day}")
        return bool(result)

limiter = RedisRateLimiter(os.environ["REDIS_URL"]) if os.getenv("REDIS_URL") else InMemoryRateLimiter()
