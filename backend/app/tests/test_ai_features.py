"""Phase 6 tests: AI commentary fallback, CricketIQ factual Q&A, unsupported refusal, summary."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.simulator.engine import persist_next_ball


def test_cricket_iq_factual_answers_and_unsupported_refusal(
    client: TestClient,
    db_session: Session,
) -> None:
    # Seed exact predictable deliveries: 4, 1, 6, wicket, 1, 0 = 12 runs, 1 wkt, 1 over, 2 boundaries
    for o in ["4", "1", "6", "wicket", "1", "dot"]:
        persist_next_ball(db_session, match_id="demo", outcome=o)

    score_ans = client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the current score?"},
    )
    assert score_ans.status_code == 200
    assert "12/1" in score_ans.json()["answer"]
    assert score_ans.json()["grounded"] is True

    bounds_ans = client.post(
        "/api/matches/demo/ask",
        json={"question": "How many boundaries have been hit?"},
    )
    assert bounds_ans.status_code == 200
    assert "2 boundaries" in bounds_ans.json()["answer"]

    last5 = client.post(
        "/api/matches/demo/ask",
        json={"question": "What happened in the last five deliveries?"},
    )
    assert last5.status_code == 200
    assert "Last 5 deliveries" in last5.json()["answer"]

    unsupported = client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the weather forecast and who will win the match?"},
    )
    assert unsupported.status_code == 200
    assert unsupported.json()["grounded"] is False
    assert "don't have enough stored match data" in unsupported.json()["answer"].lower()


def test_ball_commentary_and_innings_summary_fallbacks(
    client: TestClient,
    db_session: Session,
) -> None:
    for o in ["4", "6", "dot", "1", "wicket", "2"]:
        ball, _, _ = persist_next_ball(db_session, match_id="demo", outcome=o)
        assert ball.commentary is not None and len(ball.commentary) > 0
        assert ball.commentary_source == "fallback"

    summary = client.get("/api/matches/demo/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["ai_generated"] is True
    assert len(data["highlights"]) == 3
    assert "13/1" in data["highlights"][0]
    assert data["scoring_pattern"]
    assert data["wicket_summary"]
    assert data["momentum_summary"]


def test_match_dna_analytics_endpoint(client: TestClient, db_session: Session) -> None:
    for o in ["4", "1", "6", "2", "wicket", "1"]:
        persist_next_ball(db_session, match_id="demo", outcome=o)

    resp = client.get("/api/matches/demo/analytics")
    assert resp.status_code == 200
    body = resp.json()
    assert body["scoreboard"]["runs"] == 14
    assert body["scoreboard"]["wickets"] == 1
    assert len(body["runs_per_over"]) == 1
    assert len(body["wicket_timeline"]) == 1
    assert body["boundary_runs"] == 10
    assert body["scoring_distribution"]["fours"] == 1
    assert body["scoring_distribution"]["sixes"] == 1
