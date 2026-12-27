"""Sliding-window chat rate limiter (5 messages per user per 10 seconds).

Uses Redis sorted sets when Redis is connected for multi-instance consistency,
with an automatic in-process deque fallback for single-instance local dev.
"""

import time
from collections import defaultdict, deque

from app.core.config import get_settings
from app.websocket.pubsub import pubsub_broker


class ChatRateLimiter:
    """Enforces server-side per-user message rate limits."""

    def __init__(self) -> None:
        self._windows: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        """Clear in-memory windows (used between tests)."""
        self._windows.clear()

    async def allow(self, user_id: str, match_id: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        settings = get_settings()
        limit = settings.chat_rate_limit_max
        window = settings.chat_rate_limit_window_seconds
        now = time.time()
        key = f"krikbuzz:rl:chat:{match_id}:{user_id}"

        redis_client = pubsub_broker.redis_client
        if redis_client is not None and pubsub_broker.mode == "redis":
            try:
                cutoff = now - window
                pipe = redis_client.pipeline()
                pipe.zremrangebyscore(key, "-inf", cutoff)
                pipe.zcard(key)
                _, current_count = await pipe.execute()
                if current_count >= limit:
                    oldest = await redis_client.zrange(key, 0, 0, withscores=True)
                    retry_after = (
                        max(1, int(window - (now - oldest[0][1]))) if oldest else window
                    )
                    return False, retry_after
                pipe = redis_client.pipeline()
                pipe.zadd(key, {f"{now:.6f}": now})
                pipe.expire(key, window + 2)
                await pipe.execute()
                return True, 0
            except Exception:
                # Fall through to local sliding window
                pass

        dq = self._windows[key]
        cutoff = now - window
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= limit:
            retry_after = max(1, int(window - (now - dq[0])) + 1)
            return False, retry_after
        dq.append(now)
        return True, 0


chat_rate_limiter = ChatRateLimiter()
