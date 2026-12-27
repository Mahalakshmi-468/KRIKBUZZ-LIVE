"""Normalized SQLAlchemy ORM models for Krikbuzz Live."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    """Generate a UUID4 string identifier."""
    return str(uuid.uuid4())


class User(Base):
    """Registered fan or admin account."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('fan', 'admin')", name="ck_users_role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="fan")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Match(Base):
    """Cricket match metadata and current state."""

    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint(
            "status IN ('upcoming', 'live', 'innings_break', 'completed')",
            name="ck_matches_status",
        ),
        CheckConstraint("current_innings IN (1, 2)", name="ck_matches_current_innings"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    team_home: Mapped[str] = mapped_column(String(100), nullable=False)
    team_home_code: Mapped[str] = mapped_column(String(10), nullable=False)
    team_away: Mapped[str] = mapped_column(String(100), nullable=False)
    team_away_code: Mapped[str] = mapped_column(String(10), nullable=False)
    venue: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    format_overs: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="live")
    current_innings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    batting_team: Mapped[str] = mapped_column(String(100), nullable=False)
    bowling_team: Mapped[str] = mapped_column(String(100), nullable=False)
    target_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    balls: Mapped[list["Ball"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
        order_by="Ball.seq",
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    summaries: Mapped[list["InningsSummary"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )


class Ball(Base):
    """Single persisted delivery event with strictly increasing match sequence."""

    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        Index("ix_balls_match_seq", "match_id", "seq"),
        Index("ix_balls_match_innings_over", "match_id", "innings", "over_number"),
        CheckConstraint("seq > 0", name="ck_balls_seq_positive"),
        CheckConstraint("innings IN (1, 2)", name="ck_balls_innings"),
        CheckConstraint("runs_batter >= 0", name="ck_balls_runs_batter_nonneg"),
        CheckConstraint("extras >= 0", name="ck_balls_extras_nonneg"),
        CheckConstraint("total_runs >= 0", name="ck_balls_total_runs_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    over_number: Mapped[int] = mapped_column(Integer, nullable=False)
    ball_number: Mapped[int] = mapped_column(Integer, nullable=False)
    batter: Mapped[str] = mapped_column(String(120), nullable=False)
    bowler: Mapped[str] = mapped_column(String(120), nullable=False)
    runs_batter: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extras: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extra_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    total_runs: Mapped[int] = mapped_column(Integer, nullable=False)
    wicket: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    wicket_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    dismissed_batter: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivery_type: Mapped[str] = mapped_column(String(24), nullable=False)
    is_legal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    commentary: Mapped[str | None] = mapped_column(Text, nullable=True)
    commentary_source: Mapped[str | None] = mapped_column(String(24), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    match: Mapped["Match"] = relationship(back_populates="balls")


class Prediction(Base):
    """Over run-bucket prediction submitted by a fan before the over starts."""

    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over",
            name="uq_predictions_user_match_innings_over",
        ),
        Index("ix_predictions_match_innings_over", "match_id", "innings", "over"),
        CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name="ck_predictions_bucket"),
        CheckConstraint("innings IN (1, 2)", name="ck_predictions_innings"),
        CheckConstraint("over >= 1", name="ck_predictions_over_positive"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    over: Mapped[int] = mapped_column(Integer, nullable=False)
    bucket: Mapped[str] = mapped_column(String(10), nullable=False)
    points: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_runs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    actual_bucket: Mapped[str | None] = mapped_column(String(10), nullable=True)
    settled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="predictions")
    match: Mapped["Match"] = relationship(back_populates="predictions")


class ChatMessage(Base):
    """Moderated, persisted fan chat message scoped to a match."""

    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_match_created", "match_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    text: Mapped[str] = mapped_column(String(500), nullable=False)
    moderation_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="approved"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="chat_messages")
    match: Mapped["Match"] = relationship(back_populates="chat_messages")


class InningsSummary(Base):
    """Persisted AI-generated innings summary grounded in stored deliveries."""

    __tablename__ = "innings_summaries"
    __table_args__ = (
        Index("ix_innings_summaries_match_innings_seq", "match_id", "innings", "through_seq"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    match_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("matches.id", ondelete="CASCADE"), nullable=False
    )
    innings: Mapped[int] = mapped_column(Integer, nullable=False)
    through_seq: Mapped[int] = mapped_column(Integer, nullable=False)
    highlights_json: Mapped[str] = mapped_column(Text, nullable=False)
    scoring_pattern: Mapped[str] = mapped_column(Text, nullable=False)
    wicket_summary: Mapped[str] = mapped_column(Text, nullable=False)
    momentum_summary: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(24), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    match: Mapped["Match"] = relationship(back_populates="summaries")
