"""In-process + Redis Pub/Sub event broker for multi-instance WebSocket scaling.

When REDIS_URL is configured and reachable, published events are fanned out
across ALL backend instances via Redis Pub/Sub channels (`krikbuzz:match:{id}`).
When Redis is not configured or unavailable locally, it falls back safely to
an in-process asyncio fan-out hub (and clearly logs the mode).
"""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)

EventCallback = Callable[[str, dict[str, Any]], Awaitable[None]]


class PubSubBroker:
    """Pub/Sub abstraction supporting Redis with safe in-process fallback."""

    def __init__(self) -> None:
        self._redis: Any = None
        self._listener_task: asyncio.Task[None] | None = None
        self._callback: EventCallback | None = None
        self._mode: str = "in_memory"
        self._started = False

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def redis_client(self) -> Any:
        return self._redis

    async def start(self, on_event: EventCallback) -> None:
        """Connect to Redis if REDIS_URL is configured; otherwise run in-process."""
        self._callback = on_event
        if self._started:
            return
        self._started = True

        settings = get_settings()
        if not settings.redis_url:
            self._mode = "in_memory"
            logger.info("PubSubBroker running in in_memory mode (REDIS_URL not configured).")
            return

        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(settings.redis_url, decode_responses=True)
            await client.ping()
            self._redis = client
            self._mode = "redis"
            self._listener_task = asyncio.create_task(self._listen_redis())
            logger.info("PubSubBroker connected to Redis Pub/Sub at %s.", settings.redis_url)
        except Exception as exc:
            self._redis = None
            self._mode = "in_memory_fallback"
            logger.warning(
                "Redis unavailable (%s); falling back to in-memory Pub/Sub.",
                exc,
            )

    async def _listen_redis(self) -> None:
        assert self._redis is not None
        pubsub = self._redis.pubsub()
        try:
            await pubsub.psubscribe("krikbuzz:match:*")
            async for message in pubsub.listen():
                if message.get("type") != "pmessage":
                    continue
                channel: str = message.get("channel", "")
                raw_data: str = message.get("data", "")
                match_id = channel.rsplit(":", 1)[-1]
                try:
                    payload = json.loads(raw_data)
                except json.JSONDecodeError:
                    continue
                if self._callback is not None:
                    await self._callback(match_id, payload)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error("Redis listener stopped unexpectedly: %s", exc)
        finally:
            await pubsub.close()

    async def publish(self, match_id: str, event: dict[str, Any]) -> None:
        """Publish an event to all subscribers (via Redis when active)."""
        if self._redis is not None and self._mode == "redis":
            try:
                await self._redis.publish(
                    f"krikbuzz:match:{match_id}",
                    json.dumps(event),
                )
                return
            except Exception as exc:
                logger.warning("Redis publish failed (%s); delivering locally.", exc)

        if self._callback is not None:
            await self._callback(match_id, event)

    async def acquire_distributed_lock(self, lock_key: str, token: str, ttl_seconds: int) -> bool:
        """Acquire a Redis NX lock for multi-instance simulator coordination.

        In single-instance in-memory mode, returns True (local loop controls ticks).
        """
        if self._redis is None or self._mode != "redis":
            return True
        try:
            result = await self._redis.set(lock_key, token, nx=True, ex=ttl_seconds)
            return bool(result)
        except Exception as exc:
            logger.warning("Redis lock acquisition failed (%s); skipping tick safely.", exc)
            return False

    async def stop(self) -> None:
        if self._listener_task is not None:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
            self._listener_task = None
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None
        self._started = False


pubsub_broker = PubSubBroker()
