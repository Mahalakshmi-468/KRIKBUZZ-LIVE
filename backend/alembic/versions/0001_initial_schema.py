"""Initial normalized schema for Krikbuzz Live.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-21
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="fan"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('fan', 'admin')", name="ck_users_role"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "matches",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("team_home", sa.String(length=100), nullable=False),
        sa.Column("team_home_code", sa.String(length=10), nullable=False),
        sa.Column("team_away", sa.String(length=100), nullable=False),
        sa.Column("team_away_code", sa.String(length=10), nullable=False),
        sa.Column("venue", sa.String(length=180), nullable=False, server_default=""),
        sa.Column("format_overs", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="live"),
        sa.Column("current_innings", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("batting_team", sa.String(length=100), nullable=False),
        sa.Column("bowling_team", sa.String(length=100), nullable=False),
        sa.Column("target_score", sa.Integer(), nullable=True),
        sa.Column("result_text", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('upcoming', 'live', 'innings_break', 'completed')",
            name="ck_matches_status",
        ),
        sa.CheckConstraint("current_innings IN (1, 2)", name="ck_matches_current_innings"),
    )

    op.create_table(
        "balls",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "match_id",
            sa.String(length=64),
            sa.ForeignKey("matches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("over_number", sa.Integer(), nullable=False),
        sa.Column("ball_number", sa.Integer(), nullable=False),
        sa.Column("batter", sa.String(length=120), nullable=False),
        sa.Column("bowler", sa.String(length=120), nullable=False),
        sa.Column("runs_batter", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extras", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extra_type", sa.String(length=20), nullable=True),
        sa.Column("total_runs", sa.Integer(), nullable=False),
        sa.Column("wicket", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("wicket_type", sa.String(length=40), nullable=True),
        sa.Column("dismissed_batter", sa.String(length=120), nullable=True),
        sa.Column("delivery_type", sa.String(length=24), nullable=False),
        sa.Column("is_legal", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("commentary", sa.Text(), nullable=True),
        sa.Column("commentary_source", sa.String(length=24), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("match_id", "seq", name="uq_balls_match_seq"),
        sa.CheckConstraint("seq > 0", name="ck_balls_seq_positive"),
        sa.CheckConstraint("innings IN (1, 2)", name="ck_balls_innings"),
        sa.CheckConstraint("runs_batter >= 0", name="ck_balls_runs_batter_nonneg"),
        sa.CheckConstraint("extras >= 0", name="ck_balls_extras_nonneg"),
        sa.CheckConstraint("total_runs >= 0", name="ck_balls_total_runs_nonneg"),
    )
    op.create_index("ix_balls_match_seq", "balls", ["match_id", "seq"])
    op.create_index(
        "ix_balls_match_innings_over", "balls", ["match_id", "innings", "over_number"]
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "match_id",
            sa.String(length=64),
            sa.ForeignKey("matches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("over", sa.Integer(), nullable=False),
        sa.Column("bucket", sa.String(length=10), nullable=False),
        sa.Column("points", sa.Integer(), nullable=True),
        sa.Column("actual_runs", sa.Integer(), nullable=True),
        sa.Column("actual_bucket", sa.String(length=10), nullable=True),
        sa.Column("settled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "user_id",
            "match_id",
            "innings",
            "over",
            name="uq_predictions_user_match_innings_over",
        ),
        sa.CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name="ck_predictions_bucket"),
        sa.CheckConstraint("innings IN (1, 2)", name="ck_predictions_innings"),
        sa.CheckConstraint("over >= 1", name="ck_predictions_over_positive"),
    )
    op.create_index(
        "ix_predictions_match_innings_over", "predictions", ["match_id", "innings", "over"]
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(length=36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "match_id",
            sa.String(length=64),
            sa.ForeignKey("matches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("text", sa.String(length=500), nullable=False),
        sa.Column(
            "moderation_status", sa.String(length=24), nullable=False, server_default="approved"
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_chat_messages_match_created", "chat_messages", ["match_id", "created_at"]
    )

    op.create_table(
        "innings_summaries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "match_id",
            sa.String(length=64),
            sa.ForeignKey("matches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("innings", sa.Integer(), nullable=False),
        sa.Column("through_seq", sa.Integer(), nullable=False),
        sa.Column("highlights_json", sa.Text(), nullable=False),
        sa.Column("scoring_pattern", sa.Text(), nullable=False),
        sa.Column("wicket_summary", sa.Text(), nullable=False),
        sa.Column("momentum_summary", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_innings_summaries_match_innings_seq",
        "innings_summaries",
        ["match_id", "innings", "through_seq"],
    )


def downgrade() -> None:
    op.drop_index("ix_innings_summaries_match_innings_seq", table_name="innings_summaries")
    op.drop_table("innings_summaries")
    op.drop_index("ix_chat_messages_match_created", table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_index("ix_predictions_match_innings_over", table_name="predictions")
    op.drop_table("predictions")
    op.drop_index("ix_balls_match_innings_over", table_name="balls")
    op.drop_index("ix_balls_match_seq", table_name="balls")
    op.drop_table("balls")
    op.drop_table("matches")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
