"""Continuous cricket match simulator for the `demo` match.

Note on realism & honesty:
- Uses fictional demo franchises and fictional squad names (clearly flagged
  `is_demo=True`) so demo data is never confused with real players or matches.
- Every delivery obeys official cricket legality and scoring rules via
  `app.services.scoring`.
- Commentary generation runs asynchronously AFTER broadcasting the ball event
  so slow/unavailable LLM calls NEVER delay real-time delivery.
- Multi-instance deployments coordinate ticks via Redis distributed NX locks.
"""

import asyncio
import logging
import random
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.commentary import build_fallback_commentary, generate_ball_commentary
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import get_session_factory
from app.models.entities import Ball, Match, Prediction, User
from app.schemas.match import BallOut
from app.services.predictions import build_leaderboard, settle_completed_over
from app.services.scoring import (
    compute_all_innings_scorecards,
    is_over_complete,
    next_delivery_position,
)
from app.websocket.hub import match_hub
from app.websocket.pubsub import pubsub_broker

logger = logging.getLogger(__name__)

DEMO_MATCH_ID = "demo"

# Fictional demo rosters (explicitly simulated)
TEAMS: dict[str, dict[str, Any]] = {
    "Emerald Strikers": {
        "code": "EMS",
        "batters": [
            "Aarav Mehta", "Rohan Kulkarni", "Kabir Nair", "Vikram Desai",
            "Devansh Rao", "Arjun Khanna", "Neil Verma", "Siddharth Iyer",
            "Karan Joshi", "Pranav Shetty", "Harsh Tiwari",
        ],
        "bowlers": [
            "Sameer Qureshi", "Ishaan Bhatia", "Varun Menon", "Tushar Gill", "Aditya Sen",
        ],
    },
    "Ivory Royals": {
        "code": "IVR",
        "batters": [
            "Aniket Sharma", "Nikhil Reddy", "Zain Siddiqui", "Omkar Patil",
            "Yashwant Chauhan", "Dhruv Malhotra", "Rehan Ali", "Manav Kapoor",
            "Raghav Mishra", "Tanmay Bose", "Surya Pillai",
        ],
        "bowlers": [
            "Kunal Rajput", "Shubham Das", "Farhan Khan", "Vivek Pandey", "Arnav Sinha",
        ],
    },
}

WICKET_TYPES = ["caught", "bowled", "lbw", "run out"]

# Realistic T20 delivery outcomes (sum = 100)
OUTCOME_WEIGHTS: list[tuple[str, int]] = [
    ("dot", 28),
    ("1", 31),
    ("2", 10),
    ("3", 2),
    ("4", 12),
    ("6", 6),
    ("wicket", 5),
    ("wide", 3),
    ("no_ball", 1),
    ("bye", 1),
    ("leg_bye", 1),
]


def ensure_bootstrap_admin(db: Session) -> None:
    """Optionally seed an admin account strictly from env variables."""
    settings = get_settings()
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        return
    email = settings.bootstrap_admin_email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is None:
        db.add(
            User(
                name=settings.bootstrap_admin_name.strip() or "Match Admin",
                email=email,
                password_hash=hash_password(settings.bootstrap_admin_password),
                role="admin",
            )
        )
        db.commit()
        logger.info("Bootstrapped admin account from env: %s", email)


def ensure_demo_match(db: Session, match_id: str = DEMO_MATCH_ID) -> Match:
    """Ensure the `demo` match row exists in the database."""
    match = db.get(Match, match_id)
    if match is not None:
        return match

    home = "Emerald Strikers"
    away = "Ivory Royals"
    match = Match(
        id=match_id,
        name="Emerald Strikers vs Ivory Royals — Live Demo T20",
        team_home=home,
        team_home_code=TEAMS[home]["code"],
        team_away=away,
        team_away_code=TEAMS[away]["code"],
        venue="Krikbuzz Virtual Floodlit Arena (Simulated)",
        format_overs=20,
        is_demo=True,
        status="live",
        current_innings=1,
        batting_team=home,
        bowling_team=away,
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return match


def reset_demo_match(db: Session, match_id: str = DEMO_MATCH_ID) -> Match:
    """Reset the demo match state cleanly (admin-only action)."""
    match = ensure_demo_match(db, match_id)
    db.query(Ball).filter(Ball.match_id == match_id).delete()
    db.query(Prediction).filter(Prediction.match_id == match_id).delete()
    match.status = "live"
    match.current_innings = 1
    match.batting_team = match.team_home
    match.bowling_team = match.team_away
    match.target_score = None
    match.result_text = None
    db.commit()
    db.refresh(match)
    return match


def _pick_outcome() -> str:
    choices = [name for name, _ in OUTCOME_WEIGHTS]
    weights = [w for _, w in OUTCOME_WEIGHTS]
    return random.choices(choices, weights=weights, k=1)[0]


def _generate_delivery_fields(
    match: Match,
    existing_innings_balls: list[Ball],
    outcome: str | None = None,
) -> dict[str, Any]:
    """Compute exact cricket fields for the next simulated delivery."""
    chosen = outcome or _pick_outcome()
    legal_before = sum(1 for b in existing_innings_balls if b.is_legal)
    wickets_before = sum(1 for b in existing_innings_balls if b.wicket)

    batting_squad = TEAMS.get(match.batting_team, TEAMS["Emerald Strikers"])["batters"]
    bowling_squad = TEAMS.get(match.bowling_team, TEAMS["Ivory Royals"])["bowlers"]

    batter_idx = min(wickets_before, len(batting_squad) - 1)
    # Rotate strike between top two available batters on odd balls for realism
    on_strike_idx = batter_idx if (legal_before % 2 == 0) else min(batter_idx + 1, len(batting_squad) - 1)
    batter = batting_squad[on_strike_idx]

    is_legal = chosen not in ("wide", "no_ball")
    pos = next_delivery_position(legal_before, is_legal=is_legal)
    bowler = bowling_squad[(pos.over_number - 1) % len(bowling_squad)]

    runs_batter = 0
    extras = 0
    extra_type: str | None = None
    wicket = False
    wicket_type: str | None = None
    dismissed_batter: str | None = None
    delivery_type = "dot"

    if chosen == "dot":
        delivery_type = "dot"
    elif chosen in ("1", "2", "3"):
        runs_batter = int(chosen)
        delivery_type = "run"
    elif chosen == "4":
        runs_batter = 4
        delivery_type = "four"
    elif chosen == "6":
        runs_batter = 6
        delivery_type = "six"
    elif chosen == "wicket":
        wicket = True
        wicket_type = random.choice(WICKET_TYPES)
        dismissed_batter = batter
        delivery_type = "wicket"
    elif chosen == "wide":
        extras = 1
        extra_type = "wide"
        delivery_type = "wide"
    elif chosen == "no_ball":
        extras = 1
        extra_type = "no_ball"
        runs_batter = random.choices([0, 1, 4], weights=[55, 30, 15], k=1)[0]
        delivery_type = "no_ball"
    elif chosen == "bye":
        extras = random.choice([1, 2])
        extra_type = "bye"
        delivery_type = "bye"
    elif chosen == "leg_bye":
        extras = random.choice([1, 2])
        extra_type = "leg_bye"
        delivery_type = "leg_bye"

    return {
        "innings": match.current_innings,
        "over_number": pos.over_number,
        "ball_number": pos.ball_number,
        "batter": batter,
        "bowler": bowler,
        "runs_batter": runs_batter,
        "extras": extras,
        "extra_type": extra_type,
        "total_runs": runs_batter + extras,
        "wicket": wicket,
        "wicket_type": wicket_type,
        "dismissed_batter": dismissed_batter,
        "delivery_type": delivery_type,
        "is_legal": is_legal,
    }


def _check_and_advance_match_state(db: Session, match: Match, all_balls: list[Ball]) -> None:
    """Handle innings break, chase completion, and result text accurately."""
    scorecards = compute_all_innings_scorecards(match, all_balls)
    active = next((sc for sc in scorecards if sc.innings == match.current_innings), scorecards[0])
    max_legal_balls = match.format_overs * 6

    innings_ended = active.wickets >= 10 or active.legal_balls >= max_legal_balls

    if match.current_innings == 1 and innings_ended:
        match.target_score = active.runs + 1
        old_bat = match.batting_team
        match.batting_team = match.bowling_team
        match.bowling_team = old_bat
        match.current_innings = 2
        match.status = "live"
        return

    if match.current_innings == 2:
        if match.target_score is not None and active.runs >= match.target_score:
            wickets_left = max(0, 10 - active.wickets)
            match.status = "completed"
            match.result_text = f"{match.batting_team} won by {wickets_left} wicket(s)"
        elif innings_ended and match.target_score is not None:
            inn1_runs = match.target_score - 1
            if active.runs == inn1_runs:
                match.status = "completed"
                match.result_text = "Match tied"
            else:
                margin = inn1_runs - active.runs
                match.status = "completed"
                match.result_text = f"{match.bowling_team} won by {margin} run(s)"


def persist_next_ball(
    db: Session,
    match_id: str = DEMO_MATCH_ID,
    outcome: str | None = None,
) -> tuple[Ball, bool, int]:
    """Generate and persist ONE delivery atomically in the DB.

    Returns (ball, over_just_completed, settled_predictions_count).
    """
    match = ensure_demo_match(db, match_id)

    # Restart demo automatically once completed so the simulation runs indefinitely
    if match.status == "completed" and match.is_demo:
        match = reset_demo_match(db, match_id)

    all_balls = list(
        db.scalars(
            select(Ball).where(Ball.match_id == match_id).order_by(Ball.seq.asc())
        )
    )
    current_innings_balls = [b for b in all_balls if b.innings == match.current_innings]
    max_seq = db.scalar(
        select(func.max(Ball.seq)).where(Ball.match_id == match_id)
    ) or 0

    fields = _generate_delivery_fields(match, current_innings_balls, outcome=outcome)
    ball = Ball(
        match_id=match_id,
        seq=int(max_seq) + 1,
        **fields,
    )
    # Set immediate deterministic commentary so UI is never blank; Gemini upgrades asynchronously
    ball.commentary = build_fallback_commentary(ball)
    ball.commentary_source = "fallback"

    db.add(ball)
    db.flush()

    all_balls.append(ball)
    _check_and_advance_match_state(db, match, all_balls)
    db.commit()
    db.refresh(ball)

    # Check whether this delivery completed its over and settle predictions
    over_balls = [
        b
        for b in all_balls
        if b.innings == ball.innings and b.over_number == ball.over_number
    ]
    completed_over = is_over_complete(over_balls) and ball.is_legal
    settled = 0
    if completed_over:
        settled = settle_completed_over(db, match_id, ball.innings, ball.over_number)

    return ball, completed_over, settled


async def _enrich_commentary_async(ball_id: int, match_id: str, seq: int) -> None:
    """Non-blocking background AI commentary enrichment (never blocks live feed)."""
    settings = get_settings()
    if not settings.gemini_api_key:
        return  # Deterministic fallback already stored and broadcast

    session_factory = get_session_factory()
    db = session_factory()
    try:
        ball = db.get(Ball, ball_id)
        if ball is None:
            return
        text, source = await generate_ball_commentary(ball)
        if source == "gemini" and text:
            ball.commentary = text
            ball.commentary_source = source
            db.commit()
            await match_hub.publish(
                match_id,
                {
                    "type": "commentary",
                    "seq": seq,
                    "commentary": text,
                    "commentary_source": source,
                },
            )
    except Exception as exc:
        logger.warning("Async commentary update failed for ball %s: %s", ball_id, exc)
    finally:
        db.close()


async def broadcast_ball_and_updates(
    ball: Ball,
    settled_count: int,
) -> None:
    """Publish live ball event immediately, then optional leaderboard + AI commentary."""
    event = BallOut.model_validate(ball).to_ws_event()
    await match_hub.publish(ball.match_id, event)

    if settled_count > 0:
        session_factory = get_session_factory()
        db = session_factory()
        try:
            entries = build_leaderboard(db, ball.match_id)
            await match_hub.publish(
                ball.match_id,
                {
                    "type": "leaderboard",
                    "match_id": ball.match_id,
                    "entries": [e.model_dump() for e in entries],
                },
            )
        finally:
            db.close()

    # Non-blocking async Gemini commentary enrichment
    asyncio.create_task(_enrich_commentary_async(ball.id, ball.match_id, ball.seq))


class DemoSimulator:
    """Background loop generating one delivery every N seconds for match `demo`."""

    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._running = False

    def start(self) -> None:
        settings = get_settings()
        if not settings.simulator_enabled or self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(
            "Demo simulator started for match '%s' (interval: %.1fs).",
            settings.simulator_match_id,
            settings.simulator_interval_seconds,
        )

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _run_loop(self) -> None:
        settings = get_settings()
        match_id = settings.simulator_match_id
        interval = max(1.0, float(settings.simulator_interval_seconds))
        lock_key = f"krikbuzz:lock:sim:{match_id}"

        while self._running:
            try:
                # Distributed coordination across multiple backend instances via Redis
                token = str(uuid.uuid4())
                ttl = max(2, int(interval))
                acquired = await pubsub_broker.acquire_distributed_lock(
                    lock_key=lock_key,
                    token=token,
                    ttl_seconds=ttl,
                )
                if acquired:
                    session_factory = get_session_factory()
                    db = session_factory()
                    try:
                        ball, _completed, settled = persist_next_ball(db, match_id=match_id)
                    finally:
                        db.close()
                    await broadcast_ball_and_updates(ball, settled)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("Simulator tick error (will retry): %s", exc)

            await asyncio.sleep(interval)


demo_simulator = DemoSimulator()
