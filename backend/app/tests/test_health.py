"""Phase 1 tests verifying the FastAPI backend health contract."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_exact_contract() -> None:
    """GET /api/health must return HTTP 200 with exact JSON {'status': 'ok'}."""
    client = TestClient(app)
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_endpoint_cors_header_for_local_frontend() -> None:
    """Local Vite dev origin should be allowed via CORS."""
    client = TestClient(app)
    response = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
