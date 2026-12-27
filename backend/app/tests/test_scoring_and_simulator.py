"""Phase 3 tests: cricket scoring rules, legal/illegal balls, overs, run rate, simulator."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.entities import Ball, Match
from app.services.scoring import (
    compute_innings_scorecard,
    compute_run_rate,
    format_overs,
    next_delivery_position,
    score_prediction,
)
from app.simulator.engine import persist_next_ball


def test_format_overs_and_run_rate_helpers() -> None:
    assert format_overs(0) == "0.0"
    assert format_overs(1) == "0.1"
    assert format_overs(5) == "0.5"
    assert format_overs(6) == "1.0"
    assert format_overs(7) == "1.1"
    assert format_overs(120) == "20.0"

    assert compute_run_rate(0, 0) == 0.0
    assert compute_run_rate(12, 6) == 12.0
    assert compute_run_rate(10, 12) == 5.0
    assert compute_run_rate(7, 3) == 14.0


def test_illegal_deliveries_do_not_advance_legal_balls_or_overs(db_session: Session) -> None:
    """Wides & no-balls add extras/runs but NEVER advance overs; byes/leg-byes DO advance overs."""
    outcomes = ["1", "wide", "no_ball", "4", "bye", "leg_bye", "6", "wicket"]
    for o in outcomes:
        persist_next_ball(db_session, match_id="demo", outcome=o)

    balls = db_session.query(Ball).filter(Ball.match_id == "demo").order_by(Ball.seq.asc()).all()
    assert [b.seq for b in balls] == list(range(1, len(outcomes) + 1))

    sc = compute_innings_scorecard(1, "Emerald Strikers", "Ivory Royals", balls)
    # 8 total deliveries: 2 illegal (wide, no_ball), 6 legal (1, 4, bye, leg_bye, 6, wicket)
    assert sc.legal_balls == 6
    assert sc.overs == "1.0"
    assert sc.wides == 1
    assert sc.no_balls == 1
    assert sc.byes >= 1
    assert sc.leg_byes >= 1
    assert sc.wickets == 1
    assert sc.fours >= 1
    assert sc.sixes == 1
    assert sc.runs == sum(b.total_runs for b in balls)
    assert sc.run_rate == round(sc.runs / 1.0, 2)


def test_next_delivery_position_tracks_over_boundaries() -> None:
    assert next_delivery_position(0, True).over_number == 1
    assert next_delivery_position(0, True).ball_number == 1
    assert next_delivery_position(5, True).over_number == 1
    assert next_delivery_position(5, True).ball_number == 6
    assert next_delivery_position(5, False).over_number == 1
    assert next_delivery_position(6, True).over_number == 2
    assert next_delivery_position(6, True).ball_number == 1


def test_prediction_scoring_buckets() -> None:
    assert score_prediction("0-5", 0) == (10, "0-5")
    assert score_prediction("0-5", 5) == (10, "0-5")
    assert score_prediction("0-5", 6) == (3, "6-10")
    assert score_prediction("0-5", 11) == (0, "11+")
    assert score_prediction("6-10", 10) == (10, "6-10")
    assert score_prediction("6-10", 4) == (3, "0-5")
    assert score_prediction("6-10", 14) == (3, "11+")
    assert score_prediction("11+", 15) == (10, "11+")
    assert score_prediction("11+", 8) == (3, "6-10")
    assert score_prediction("11+", 2) == (0, "0-5")


def test_balls_since_endpoint_and_matches_listing(client: TestClient, admin_auth: dict) -> None:
    matches = client.get("/api/matches")
    assert matches.status_code == 200
    match_ids = [m["id"] for m in matches.json()]
    assert "demo" in match_ids

    sim = client.post("/api/matches/demo/simulate", json={"count": 5}, headers=admin_auth["headers"])
    assert sim.status_code == 200

    all_balls = client.get("/api/matches/demo/balls?since=0")
    assert all_balls.status_code == 200
    assert [b["seq"] for b in all_balls.json()["balls"]] == [1, 2, 3, 4, 5]

    missed = client.get("/api/matches/demo/balls?since=3")
    assert missed.status_code == 200
    assert [b["seq"] for b in missed.json()["balls"]] == [4, 5]


def test_innings_switches_after_10_wickets(db_session: Session) -> None:
    for _ in range(10):
        persist_next_ball(db_session, match_id="demo", outcome="wicket")

    match = db_session.get(Match, "demo")
    assert match is not None
    assert match.current_innings == 2
    assert match.target_score == 1
    assert match.batting_team == "Ivory Royals"
