"""REST routes for matches, balls, analytics, predictions, leaderboard, chat, AI, and simulation."""

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.cricket_iq import ask_the_match
from app.ai.moderation import moderate_chat_message
from app.ai.summary import generate_innings_summary
from app.api.deps import get_current_user, require_admin
from app.database.session import get_db
from app.models.entities import Ball, ChatMessage, InningsSummary, Match, Prediction, User
from app.schemas.match import (
    AskRequest,
    AskResponse,
    BallOut,
    BallsResponse,
    ChatCreateRequest,
    ChatMessageOut,
    EngagementOut,
    InningsSummaryOut,
    LeaderboardResponse,
    MatchSummary,
    PredictionCreateRequest,
    PredictionOut,
    SimulateRequest,
    SimulateResponse,
)
from app.services.analytics import compute_match_analytics
from app.services.predictions import build_leaderboard, submit_prediction
from app.services.rate_limit import chat_rate_limiter
from app.services.scoring import compute_all_innings_scorecards
from app.simulator.engine import (
    broadcast_ball_and_updates,
    ensure_demo_match,
    persist_next_ball,
    reset_demo_match,
)
from app.websocket.hub import match_hub

router = APIRouter(prefix="/matches", tags=["matches"])


def _get_match_or_404(db: Session, match_id: str) -> Match:
    match = db.get(Match, match_id)
    if match is None and match_id == "demo":
        match = ensure_demo_match(db, "demo")
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Match '{match_id}' not found.",
        )
    return match


def _build_match_summary(db: Session, match: Match) -> MatchSummary:
    balls = list(
        db.scalars(
            select(Ball).where(Ball.match_id == match.id).order_by(Ball.seq.asc())
        )
    )
    scorecards = compute_all_innings_scorecards(match, balls)
    active = next(
        (sc for sc in scorecards if sc.innings == match.current_innings),
        scorecards[0],
    )
    recent = [BallOut.model_validate(b) for b in balls[-12:]]
    return MatchSummary(
        id=match.id,
        name=match.name,
        team_home=match.team_home,
        team_home_code=match.team_home_code,
        team_away=match.team_away,
        team_away_code=match.team_away_code,
        venue=match.venue,
        format_overs=match.format_overs,
        is_demo=match.is_demo,
        status=match.status,
        current_innings=match.current_innings,
        batting_team=match.batting_team,
        bowling_team=match.bowling_team,
        target_score=match.target_score,
        result_text=match.result_text,
        created_at=match.created_at,
        scoreboard=active,
        innings_scores=scorecards,
        recent_balls=recent,
    )


@router.get("", response_model=list[MatchSummary], summary="List all matches")
def list_matches(db: Session = Depends(get_db)) -> list[MatchSummary]:
    """Return all matches with live database-computed scoreboard totals."""
    matches = list(db.scalars(select(Match).order_by(Match.is_demo.desc(), Match.created_at.desc())))
    if not matches:
        matches = [ensure_demo_match(db, "demo")]
    return [_build_match_summary(db, m) for m in matches]


@router.get("/{match_id}", response_model=MatchSummary, summary="Get single match details")
def get_match(match_id: str, db: Session = Depends(get_db)) -> MatchSummary:
    """Return full match metadata and computed scoreboard."""
    match = _get_match_or_404(db, match_id)
    return _build_match_summary(db, match)


@router.get(
    "/{match_id}/balls",
    response_model=BallsResponse,
    summary="Fetch balls strictly after sequence number",
)
def get_match_balls(
    match_id: str,
    since: int = Query(default=0, ge=0, description="Return all balls with seq > since"),
    db: Session = Depends(get_db),
) -> BallsResponse:
    """Exact contract: returns {'balls': [...]} ordered by seq ASC."""
    _get_match_or_404(db, match_id)
    balls = list(
        db.scalars(
            select(Ball)
            .where(Ball.match_id == match_id, Ball.seq > since)
            .order_by(Ball.seq.asc())
        )
    )
    return BallsResponse(balls=[BallOut.model_validate(b) for b in balls])


@router.get(
    "/{match_id}/analytics",
    summary="MatchDNA analytics computed from stored deliveries",
)
def get_match_analytics(
    match_id: str,
    innings: int | None = Query(default=None, ge=1, le=2),
    db: Session = Depends(get_db),
) -> dict:
    match = _get_match_or_404(db, match_id)
    balls = list(
        db.scalars(
            select(Ball).where(Ball.match_id == match_id).order_by(Ball.seq.asc())
        )
    )
    return compute_match_analytics(match, balls, innings=innings)


@router.post(
    "/{match_id}/predictions",
    response_model=PredictionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an over run-bucket prediction",
)
def create_prediction(
    match_id: str,
    payload: PredictionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PredictionOut:
    """Auth required. One prediction per user per over; locked when over starts."""
    match = _get_match_or_404(db, match_id)
    pred = submit_prediction(db, match, current_user, payload)
    return PredictionOut.model_validate(pred)


@router.get(
    "/{match_id}/predictions/me",
    response_model=list[PredictionOut],
    summary="Get authenticated user's predictions for a match",
)
def get_my_predictions(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PredictionOut]:
    _get_match_or_404(db, match_id)
    rows = list(
        db.scalars(
            select(Prediction)
            .where(Prediction.match_id == match_id, Prediction.user_id == current_user.id)
            .order_by(Prediction.innings.desc(), Prediction.over.desc())
        )
    )
    return [PredictionOut.model_validate(p) for p in rows]


@router.get(
    "/{match_id}/leaderboard",
    response_model=LeaderboardResponse,
    summary="Get prediction leaderboard computed from settled predictions",
)
def get_leaderboard(match_id: str, db: Session = Depends(get_db)) -> LeaderboardResponse:
    _get_match_or_404(db, match_id)
    return LeaderboardResponse(match_id=match_id, entries=build_leaderboard(db, match_id))


@router.get(
    "/{match_id}/chat",
    response_model=list[ChatMessageOut],
    summary="Get recent persisted fan chat messages",
)
def list_chat_messages(
    match_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[ChatMessageOut]:
    _get_match_or_404(db, match_id)
    rows = db.execute(
        select(ChatMessage, User.name)
        .join(User, User.id == ChatMessage.user_id)
        .where(ChatMessage.match_id == match_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
    ).all()
    rows.reverse()
    return [
        ChatMessageOut(
            id=msg.id,
            match_id=msg.match_id,
            user_id=msg.user_id,
            user_name=user_name,
            text=msg.text,
            moderation_status=msg.moderation_status,
            created_at=msg.created_at,
        )
        for msg, user_name in rows
    ]


@router.post(
    "/{match_id}/chat",
    response_model=ChatMessageOut,
    status_code=status.HTTP_201_CREATED,
    summary="Post a moderated fan chat message",
)
async def post_chat_message(
    match_id: str,
    payload: ChatCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatMessageOut:
    """Enforces 5 msgs/10s rate limit + AI moderation (HTTP 422 on abusive text)."""
    _get_match_or_404(db, match_id)

    cleaned_text = payload.text.strip()
    if not cleaned_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message text cannot be blank.",
        )

    allowed, retry_after = await chat_rate_limiter.allow(current_user.id, match_id)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: max 5 messages per 10 seconds. Retry in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )

    mod = await moderate_chat_message(cleaned_text)
    if not mod.allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=mod.reason or "Message rejected by moderation.",
        )

    msg = ChatMessage(
        user_id=current_user.id,
        match_id=match_id,
        text=cleaned_text,
        moderation_status="approved",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    out = ChatMessageOut(
        id=msg.id,
        match_id=msg.match_id,
        user_id=msg.user_id,
        user_name=current_user.name,
        text=msg.text,
        moderation_status=msg.moderation_status,
        created_at=msg.created_at,
    )
    await match_hub.publish(
        match_id,
        {
            "type": "chat",
            **out.model_dump(mode="json"),
        },
    )
    return out


@router.post(
    "/{match_id}/ask",
    response_model=AskResponse,
    summary="CricketIQ — ask grounded natural-language questions about the match",
)
async def ask_match_question(
    match_id: str,
    payload: AskRequest,
    db: Session = Depends(get_db),
) -> AskResponse:
    match = _get_match_or_404(db, match_id)
    balls = list(
        db.scalars(
            select(Ball).where(Ball.match_id == match_id).order_by(Ball.seq.asc())
        )
    )
    answer, source, grounded = await ask_the_match(payload.question, match, balls)
    return AskResponse(answer=answer, source=source, grounded=grounded)


@router.get(
    "/{match_id}/summary",
    response_model=InningsSummaryOut,
    summary="AI-generated innings summary grounded in stored balls",
)
async def get_innings_summary(
    match_id: str,
    innings: int | None = Query(default=None, ge=1, le=2),
    db: Session = Depends(get_db),
) -> InningsSummaryOut:
    match = _get_match_or_404(db, match_id)
    target_innings = innings if innings in (1, 2) else match.current_innings
    balls = list(
        db.scalars(
            select(Ball).where(Ball.match_id == match_id).order_by(Ball.seq.asc())
        )
    )
    through_seq = max((b.seq for b in balls if b.innings == target_innings), default=0)

    cached = db.scalar(
        select(InningsSummary)
        .where(
            InningsSummary.match_id == match_id,
            InningsSummary.innings == target_innings,
            InningsSummary.through_seq == through_seq,
        )
        .order_by(InningsSummary.id.desc())
        .limit(1)
    )
    if cached is not None:
        return InningsSummaryOut(
            match_id=match_id,
            innings=target_innings,
            through_seq=through_seq,
            highlights=json.loads(cached.highlights_json),
            scoring_pattern=cached.scoring_pattern,
            wicket_summary=cached.wicket_summary,
            momentum_summary=cached.momentum_summary,
            source=cached.source,
            ai_generated=True,
            created_at=cached.created_at,
        )

    generated = await generate_innings_summary(match, balls, target_innings)
    record = InningsSummary(
        match_id=match_id,
        innings=target_innings,
        through_seq=through_seq,
        highlights_json=json.dumps(generated["highlights"]),
        scoring_pattern=generated["scoring_pattern"],
        wicket_summary=generated["wicket_summary"],
        momentum_summary=generated["momentum_summary"],
        source=generated["source"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return InningsSummaryOut(
        match_id=match_id,
        innings=target_innings,
        through_seq=through_seq,
        highlights=generated["highlights"],
        scoring_pattern=generated["scoring_pattern"],
        wicket_summary=generated["wicket_summary"],
        momentum_summary=generated["momentum_summary"],
        source=generated["source"],
        ai_generated=True,
        created_at=record.created_at,
    )


@router.get(
    "/{match_id}/engagement",
    response_model=EngagementOut,
    summary="CrowdSense fan engagement metrics derived from persisted DB rows",
)
def get_engagement_metrics(match_id: str, db: Session = Depends(get_db)) -> EngagementOut:
    _get_match_or_404(db, match_id)

    total_chat = db.scalar(
        select(func.count(ChatMessage.id)).where(ChatMessage.match_id == match_id)
    ) or 0
    active_chat_users = db.scalar(
        select(func.count(func.distinct(ChatMessage.user_id))).where(
            ChatMessage.match_id == match_id
        )
    ) or 0
    total_preds = db.scalar(
        select(func.count(Prediction.id)).where(Prediction.match_id == match_id)
    ) or 0
    unique_predictors = db.scalar(
        select(func.count(func.distinct(Prediction.user_id))).where(
            Prediction.match_id == match_id
        )
    ) or 0
    registered_fans = db.scalar(
        select(func.count(User.id)).where(User.role == "fan")
    ) or 0

    one_min_ago = datetime.now(timezone.utc) - timedelta(minutes=1)
    recent_chat = db.scalar(
        select(func.count(ChatMessage.id)).where(
            ChatMessage.match_id == match_id,
            ChatMessage.created_at >= one_min_ago,
        )
    ) or 0

    bucket_rows = db.execute(
        select(Prediction.bucket, func.count(Prediction.id))
        .where(Prediction.match_id == match_id)
        .group_by(Prediction.bucket)
    ).all()
    distribution = {"0-5": 0, "6-10": 0, "11+": 0}
    for bucket, count in bucket_rows:
        if bucket in distribution:
            distribution[bucket] = int(count)

    participation_pct = (
        round((unique_predictors / registered_fans) * 100, 1)
        if registered_fans > 0
        else 0.0
    )

    return EngagementOut(
        match_id=match_id,
        total_chat_messages=int(total_chat),
        active_chat_users=int(active_chat_users),
        total_predictions=int(total_preds),
        unique_predictors=int(unique_predictors),
        registered_fans=int(registered_fans),
        participation_rate_pct=participation_pct,
        prediction_distribution=distribution,
        recent_chat_per_minute=int(recent_chat),
    )


@router.post(
    "/{match_id}/simulate",
    response_model=SimulateResponse,
    summary="Admin-only: generate one or more simulated deliveries",
)
async def simulate_match(
    match_id: str,
    payload: SimulateRequest = SimulateRequest(),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SimulateResponse:
    """Strictly enforced admin-only endpoint."""
    _get_match_or_404(db, match_id)

    if payload.reset:
        reset_demo_match(db, match_id)
        await match_hub.publish(
            match_id,
            {"type": "match_reset", "match_id": match_id},
        )
        return SimulateResponse(
            match_id=match_id,
            generated_count=0,
            latest_seq=0,
            balls=[],
        )

    generated: list[BallOut] = []
    for _ in range(payload.count):
        ball, _completed, settled = persist_next_ball(db, match_id=match_id)
        await broadcast_ball_and_updates(ball, settled)
        generated.append(BallOut.model_validate(ball))

    latest_seq = generated[-1].seq if generated else 0
    return SimulateResponse(
        match_id=match_id,
        generated_count=len(generated),
        latest_seq=latest_seq,
        balls=generated,
    )
