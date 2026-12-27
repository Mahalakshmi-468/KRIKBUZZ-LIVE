"""WebSocket real-time endpoint: /ws?matchId=<id>&since=<seq>.

Atomic replay-before-live algorithm prevents gaps AND duplicates:
1. Register subscriber queue FIRST.
2. Query persisted balls with `seq > since` ordered ASC.
3. Replay every missed ball to the client while tracking `last_sent_seq`.
4. Stream live events from the queue, skipping any `ball` event with `seq <= last_sent_seq`.
"""

import asyncio
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.database.session import get_session_factory
from app.models.entities import Ball
from app.schemas.match import BallOut
from app.websocket.hub import match_hub

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def match_websocket(
    websocket: WebSocket,
    match_id: str = Query(default="demo", alias="matchId"),
    since: int = Query(default=0, ge=0),
) -> None:
    await websocket.accept()

    # Step 1: Subscribe BEFORE reading DB snapshot to avoid race-condition gaps
    queue = match_hub.subscribe(match_id)
    last_sent_seq = since

    try:
        # Step 2: Replay missed deliveries strictly in ascending sequence order
        session_factory = get_session_factory()
        db = session_factory()
        try:
            missed_balls = list(
                db.scalars(
                    select(Ball)
                    .where(Ball.match_id == match_id, Ball.seq > since)
                    .order_by(Ball.seq.asc())
                )
            )
            replay_events = [BallOut.model_validate(b).to_ws_event() for b in missed_balls]
        finally:
            db.close()

        # Step 3: Send replayed deliveries
        for event in replay_events:
            await websocket.send_json(event)
            if event["seq"] > last_sent_seq:
                last_sent_seq = event["seq"]

        # Step 4: Forward live events, skipping duplicates already replayed
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=25.0)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
                continue

            if event.get("type") == "ball":
                seq = int(event.get("seq", 0))
                if seq <= last_sent_seq:
                    continue
                last_sent_seq = seq
            elif event.get("type") == "match_reset":
                last_sent_seq = 0

            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug("WebSocket closed on match %s: %s", match_id, exc)
    finally:
        match_hub.unsubscribe(match_id, queue)
