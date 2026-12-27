"""Phase 5 tests: predictions, locking, settlement, leaderboard, chat rate limit, moderation."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.simulator.engine import persist_next_ball


def test_prediction_lifecycle_locking_and_leaderboard_scoring(
    client: TestClient,
    db_session: Session,
    fan_auth: dict,
    fan2_auth: dict,
) -> None:
    # Fan 1 predicts 6-10 for over 1, Fan 2 predicts 0-5 for over 1
    p1 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "6-10"},
        headers=fan_auth["headers"],
    )
    assert p1.status_code == 201

    p2 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "0-5"},
        headers=fan2_auth["headers"],
    )
    assert p2.status_code == 201

    # Duplicate prediction for same over rejected
    dup = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "11+"},
        headers=fan_auth["headers"],
    )
    assert dup.status_code == 409

    # Bowl 1 ball of over 1 -> over 1 is now LOCKED
    persist_next_ball(db_session, match_id="demo", outcome="1")
    locked = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "11+"},
        headers=fan_auth["headers"],
    )
    assert locked.status_code == 409

    # Finish over 1 with five more singles -> total over 1 runs = 6 (bucket "6-10")
    for _ in range(5):
        persist_next_ball(db_session, match_id="demo", outcome="1")

    lb = client.get("/api/matches/demo/leaderboard")
    assert lb.status_code == 200
    entries = lb.json()["entries"]
    assert len(entries) == 2
    # Fan 1 predicted "6-10" (exact -> 10 pts); Fan 2 predicted "0-5" (adjacent -> 3 pts)
    assert entries[0]["name"] == "Priya Fan"
    assert entries[0]["points"] == 10
    assert entries[0]["exact_hits"] == 1
    assert entries[1]["name"] == "Arjun Fan"
    assert entries[1]["points"] == 3
    assert entries[1]["adjacent_hits"] == 1


def test_chat_moderation_blocks_abusive_with_422(client: TestClient, fan_auth: dict) -> None:
    ok = client.post(
        "/api/matches/demo/chat",
        json={"text": "What a cracking cover drive!"},
        headers=fan_auth["headers"],
    )
    assert ok.status_code == 201
    assert ok.json()["text"] == "What a cracking cover drive!"

    abusive = client.post(
        "/api/matches/demo/chat",
        json={"text": "You are such a stupid idiot"},
        headers=fan_auth["headers"],
    )
    assert abusive.status_code == 422

    # Verify rejected message was NOT persisted
    history = client.get("/api/matches/demo/chat")
    assert history.status_code == 200
    texts = [m["text"] for m in history.json()]
    assert "What a cracking cover drive!" in texts
    assert "You are such a stupid idiot" not in texts


def test_chat_rate_limit_enforces_five_per_ten_seconds(client: TestClient, fan_auth: dict) -> None:
    for i in range(5):
        resp = client.post(
            "/api/matches/demo/chat",
            json={"text": f"Go team! Cheer {i + 1}"},
            headers=fan_auth["headers"],
        )
        assert resp.status_code == 201

    sixth = client.post(
        "/api/matches/demo/chat",
        json={"text": "One message too many"},
        headers=fan_auth["headers"],
    )
    assert sixth.status_code == 429
    assert "Retry-After" in sixth.headers


def test_engagement_endpoint_reflects_real_counts(client: TestClient, fan_auth: dict) -> None:
    client.post(
        "/api/matches/demo/chat",
        json={"text": "Excited for this over!"},
        headers=fan_auth["headers"],
    )
    client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "11+"},
        headers=fan_auth["headers"],
    )

    eng = client.get("/api/matches/demo/engagement")
    assert eng.status_code == 200
    body = eng.json()
    assert body["total_chat_messages"] == 1
    assert body["active_chat_users"] == 1
    assert body["total_predictions"] == 1
    assert body["prediction_distribution"]["11+"] == 1
