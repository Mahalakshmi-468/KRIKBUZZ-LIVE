"""Transactional prediction management, locking, settlement, and leaderboard."""

from collections import defaultdict

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import Ball, Match, Prediction, User
from app.schemas.match import LeaderboardEntry, PredictionCreateRequest
from app.services.scoring import (
    compute_over_runs,
    is_over_complete,
    score_prediction,
)


def compute_badge(points: int, exact_hits: int) -> str:
    """Assign a fan achievement badge derived purely from real points."""
    if points >= 50 or exact_hits >= 4:
        return "Match Oracle"
    if points >= 25 or exact_hits >= 2:
        return "Boundary Analyst"
    if points >= 10:
        return "Sharp Reader"
    if points > 0:
        return "Rising Fan"
    return "Rookie Predictor"


def is_over_locked(db: Session, match: Match, innings: int, over: int) -> bool:
    """Return True if the requested over has already started or completed."""
    if innings < match.current_innings:
        return True
    first_ball = db.scalar(
        select(Ball.id)
        .where(
            Ball.match_id == match.id,
            Ball.innings == innings,
            Ball.over_number == over,
        )
        .limit(1)
    )
    return first_ball is not None


def submit_prediction(
    db: Session,
    match: Match,
    user: User,
    payload: PredictionCreateRequest,
) -> Prediction:
    """Create a locked-safe prediction enforcing one prediction per user per over."""
    if payload.over > match.format_overs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Over must be between 1 and {match.format_overs} for this match.",
        )

    if match.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Predictions are closed because the match is completed.",
        )

    if is_over_locked(db, match, payload.innings, payload.over):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Predictions for innings {payload.innings}, over {payload.over} are locked because the over has already started.",
        )

    existing = db.scalar(
        select(Prediction).where(
            Prediction.user_id == user.id,
            Prediction.match_id == match.id,
            Prediction.innings == payload.innings,
            Prediction.over == payload.over,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted a prediction for this over.",
        )

    prediction = Prediction(
        user_id=user.id,
        match_id=match.id,
        innings=payload.innings,
        over=payload.over,
        bucket=payload.bucket,
    )
    db.add(prediction)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate prediction for this over is not allowed.",
        ) from exc
    db.refresh(prediction)
    return prediction


def settle_completed_over(
    db: Session,
    match_id: str,
    innings: int,
    over: int,
) -> int:
    """Transactionally score all unsettled predictions if the over is complete.

    Returns the number of predictions settled.
    """
    over_balls = list(
        db.scalars(
            select(Ball)
            .where(
                Ball.match_id == match_id,
                Ball.innings == innings,
                Ball.over_number == over,
            )
            .order_by(Ball.seq.asc())
        )
    )
    if not over_balls or not is_over_complete(over_balls):
        return 0

    pending = list(
        db.scalars(
            select(Prediction).where(
                Prediction.match_id == match_id,
                Prediction.innings == innings,
                Prediction.over == over,
                Prediction.settled.is_(False),
            )
        )
    )
    if not pending:
        return 0

    actual_runs = compute_over_runs(over_balls)
    for pred in pending:
        pts, actual_bucket = score_prediction(pred.bucket, actual_runs)
        pred.points = pts
        pred.actual_runs = actual_runs
        pred.actual_bucket = actual_bucket
        pred.settled = True

    db.commit()
    return len(pending)


def build_leaderboard(db: Session, match_id: str) -> list[LeaderboardEntry]:
    """Compute ranked leaderboard from actual prediction records in the database."""
    rows = db.execute(
        select(Prediction, User.name)
        .join(User, User.id == Prediction.user_id)
        .where(Prediction.match_id == match_id)
    ).all()

    agg: dict[str, dict] = defaultdict(
        lambda: {
            "name": "",
            "points": 0,
            "total_predictions": 0,
            "settled_predictions": 0,
            "exact_hits": 0,
            "adjacent_hits": 0,
        }
    )

    for pred, user_name in rows:
        bucket = agg[pred.user_id]
        bucket["name"] = user_name
        bucket["total_predictions"] += 1
        if pred.settled:
            bucket["settled_predictions"] += 1
            pts = int(pred.points or 0)
            bucket["points"] += pts
            if pts == 10:
                bucket["exact_hits"] += 1
            elif pts == 3:
                bucket["adjacent_hits"] += 1

    sorted_rows = sorted(
        agg.items(),
        key=lambda item: (
            -item[1]["points"],
            -item[1]["exact_hits"],
            -item[1]["settled_predictions"],
            item[1]["name"].lower(),
        ),
    )

    entries: list[LeaderboardEntry] = []
    for idx, (user_id, data) in enumerate(sorted_rows, start=1):
        entries.append(
            LeaderboardEntry(
                rank=idx,
                user_id=user_id,
                name=data["name"],
                points=data["points"],
                total_predictions=data["total_predictions"],
                settled_predictions=data["settled_predictions"],
                exact_hits=data["exact_hits"],
                adjacent_hits=data["adjacent_hits"],
                badge=compute_badge(data["points"], data["exact_hits"]),
            )
        )
    return entries
