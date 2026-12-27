"""Pydantic schemas for matches, deliveries, analytics, predictions, chat, and AI."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

BucketType = Literal["0-5", "6-10", "11+"]


class BallOut(BaseModel):
    """Serialized delivery event used in REST and WebSocket payloads."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    match_id: str
    innings: int
    seq: int
    over_number: int
    ball_number: int
    batter: str
    bowler: str
    runs_batter: int
    extras: int
    extra_type: str | None = None
    total_runs: int
    wicket: bool
    wicket_type: str | None = None
    dismissed_batter: str | None = None
    delivery_type: str
    is_legal: bool
    commentary: str | None = None
    commentary_source: str | None = None
    created_at: datetime

    def to_ws_event(self) -> dict[str, Any]:
        """Convert to WebSocket JSON event with required type='ball' and seq."""
        return {
            "type": "ball",
            "id": self.id,
            "match_id": self.match_id,
            "innings": self.innings,
            "seq": self.seq,
            "over_number": self.over_number,
            "ball_number": self.ball_number,
            "batter": self.batter,
            "bowler": self.bowler,
            "runs_batter": self.runs_batter,
            "extras": self.extras,
            "extra_type": self.extra_type,
            "total_runs": self.total_runs,
            "wicket": self.wicket,
            "wicket_type": self.wicket_type,
            "dismissed_batter": self.dismissed_batter,
            "delivery_type": self.delivery_type,
            "is_legal": self.is_legal,
            "commentary": self.commentary,
            "commentary_source": self.commentary_source,
            "created_at": self.created_at.isoformat(),
        }


class BallsResponse(BaseModel):
    """Exact contract for GET /api/matches/:id/balls?since=<seq>."""

    balls: list[BallOut]


class InningsScorecard(BaseModel):
    """Computed scorecard totals derived purely from stored deliveries."""

    innings: int
    batting_team: str
    bowling_team: str
    runs: int
    wickets: int
    legal_balls: int
    overs: str
    run_rate: float
    extras: int
    wides: int
    no_balls: int
    byes: int
    leg_byes: int
    fours: int
    sixes: int
    dots: int
    completed_overs: int
    next_predictable_over: int
    current_batter: str | None = None
    current_bowler: str | None = None
    last_seq: int


class MatchSummary(BaseModel):
    """Match metadata paired with computed real-time scoreboard state."""

    id: str
    name: str
    team_home: str
    team_home_code: str
    team_away: str
    team_away_code: str
    venue: str
    format_overs: int
    is_demo: bool
    status: str
    current_innings: int
    batting_team: str
    bowling_team: str
    target_score: int | None = None
    result_text: str | None = None
    created_at: datetime
    scoreboard: InningsScorecard
    innings_scores: list[InningsScorecard] = Field(default_factory=list)
    recent_balls: list[BallOut] = Field(default_factory=list)


class PredictionCreateRequest(BaseModel):
    """Exact contract for POST /api/matches/:id/predictions."""

    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=1, le=50)
    bucket: BucketType


class PredictionOut(BaseModel):
    """Persisted prediction record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    match_id: str
    innings: int
    over: int
    bucket: str
    points: int | None = None
    actual_runs: int | None = None
    actual_bucket: str | None = None
    settled: bool
    created_at: datetime


class LeaderboardEntry(BaseModel):
    """Aggregated fan leaderboard row computed strictly from settled predictions."""

    rank: int
    user_id: str
    name: str
    points: int
    total_predictions: int
    settled_predictions: int
    exact_hits: int
    adjacent_hits: int
    badge: str


class LeaderboardResponse(BaseModel):
    """Response for GET /api/matches/:id/leaderboard."""

    match_id: str
    entries: list[LeaderboardEntry]


class ChatCreateRequest(BaseModel):
    """Exact contract for POST /api/matches/:id/chat."""

    text: str = Field(min_length=1, max_length=500)


class ChatMessageOut(BaseModel):
    """Persisted chat message record."""

    id: str
    match_id: str
    user_id: str
    user_name: str
    text: str
    moderation_status: str
    created_at: datetime


class AskRequest(BaseModel):
    """Exact contract for POST /api/matches/:id/ask."""

    question: str = Field(min_length=1, max_length=400)


class AskResponse(BaseModel):
    """Exact contract for POST /api/matches/:id/ask."""

    answer: str
    source: str | None = None
    grounded: bool = True


class SimulateRequest(BaseModel):
    """Optional parameters for admin-only POST /api/matches/:id/simulate."""

    count: int = Field(default=1, ge=1, le=30)
    reset: bool = False


class SimulateResponse(BaseModel):
    """Result of an admin simulation action."""

    match_id: str
    generated_count: int
    latest_seq: int
    balls: list[BallOut]


class InningsSummaryOut(BaseModel):
    """AI-generated innings summary grounded in stored match data."""

    match_id: str
    innings: int
    through_seq: int
    highlights: list[str]
    scoring_pattern: str
    wicket_summary: str
    momentum_summary: str
    source: str
    ai_generated: bool = True
    created_at: datetime


class EngagementOut(BaseModel):
    """CrowdSense fan engagement metrics derived strictly from DB counts."""

    match_id: str
    total_chat_messages: int
    active_chat_users: int
    total_predictions: int
    unique_predictors: int
    registered_fans: int
    participation_rate_pct: float
    prediction_distribution: dict[str, int]
    recent_chat_per_minute: int
