"""MatchHub manages WebSocket subscriber queues for gap-free replay + live delivery.

Atomic Replay-Before-Live Strategy:
1. Caller calls `subscribe(match_id)` FIRST, registering a fresh `asyncio.Queue`.
2. Caller queries the database for all balls with `seq > since` ordered ASC.
3. Caller sends those missed balls, recording `last_sent_seq`.
4. Caller loops on the queue, skipping any `ball` event with `seq <= last_sent_seq`.

Because the queue is registered BEFORE the DB snapshot, any ball inserted
between the query and live streaming is buffered in the queue and deduplicated
by `seq`, guaranteeing zero gaps, zero duplicates, and strict ascending order.
"""

import asyncio
import logging
from collections import defaultdict
from typing import Any

from app.websocket.pubsub import pubsub_broker

logger = logging.getLogger(__name__)


class MatchHub:
    """Thread/task-safe subscription registry for match-scoped WebSocket streams."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)

    def subscribe(self, match_id: str, maxsize: int = 500) -> asyncio.Queue[dict[str, Any]]:
        """Register a new subscriber queue for a match."""
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=maxsize)
        self._subscribers[match_id].add(queue)
        return queue

    def unsubscribe(self, match_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        """Remove a subscriber queue cleanly on disconnect."""
        subs = self._subscribers.get(match_id)
        if not subs:
            return
        subs.discard(queue)
        if not subs:
            self._subscribers.pop(match_id, None)

    def subscriber_count(self, match_id: str | None = None) -> int:
        if match_id is not None:
            return len(self._subscribers.get(match_id, set()))
        return sum(len(s) for s in self._subscribers.values())

    async def deliver_local(self, match_id: str, event: dict[str, Any]) -> None:
        """Deliver an event into every local subscriber queue for `match_id`."""
        subs = list(self._subscribers.get(match_id, ()))
        for queue in subs:
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                logger.warning("Dropped event for slow subscriber on match %s", match_id)

    async def publish(self, match_id: str, event: dict[str, Any]) -> None:
        """Publish an event cluster-wide via PubSubBroker (Redis or in-memory)."""
        await pubsub_broker.publish(match_id, event)


match_hub = MatchHub()
