"""Phase 4 tests: WebSocket real-time streaming, reconnect replay, and duplicate prevention."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.simulator.engine import persist_next_ball


def test_websocket_replays_missed_balls_then_streams_live_without_duplicates(
    client: TestClient,
    db_session: Session,
    admin_auth: dict,
) -> None:
    # Seed 5 balls before client reconnects
    for _ in range(5):
        persist_next_ball(db_session, match_id="demo", outcome="1")

    # Client reconnects claiming last processed seq = 2 -> must replay 3, 4, 5
    with client.websocket_connect("/ws?matchId=demo&since=2") as ws:
        replayed = [ws.receive_json() for _ in range(3)]
        assert [m["type"] for m in replayed] == ["ball", "ball", "ball"]
        assert [m["seq"] for m in replayed] == [3, 4, 5]

        # Now generate 2 live deliveries while connected
        sim = client.post(
            "/api/matches/demo/simulate",
            json={"count": 2},
            headers=admin_auth["headers"],
        )
        assert sim.status_code == 200

        live_events = [ws.receive_json() for _ in range(2)]
        assert [m["type"] for m in live_events] == ["ball", "ball"]
        assert [m["seq"] for m in live_events] == [6, 7]


def test_multiple_concurrent_fans_receive_same_ordered_stream(
    client: TestClient,
    admin_auth: dict,
) -> None:
    with (
        client.websocket_connect("/ws?matchId=demo&since=0") as ws1,
        client.websocket_connect("/ws?matchId=demo&since=0") as ws2,
        client.websocket_connect("/ws?matchId=demo&since=0") as ws3,
    ):
        resp = client.post(
            "/api/matches/demo/simulate",
            json={"count": 3},
            headers=admin_auth["headers"],
        )
        assert resp.status_code == 200

        seqs_1 = [ws1.receive_json()["seq"] for _ in range(3)]
        seqs_2 = [ws2.receive_json()["seq"] for _ in range(3)]
        seqs_3 = [ws3.receive_json()["seq"] for _ in range(3)]

        assert seqs_1 == [1, 2, 3]
        assert seqs_2 == [1, 2, 3]
        assert seqs_3 == [1, 2, 3]
