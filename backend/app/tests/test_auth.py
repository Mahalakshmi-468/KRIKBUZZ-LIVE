"""Phase 2 tests: signup, login, JWT auth, invalid credentials, and role enforcement."""

from fastapi.testclient import TestClient


def test_signup_and_login_contract(client: TestClient) -> None:
    signup_resp = client.post(
        "/api/auth/signup",
        json={"email": "user@example.com", "password": "password123", "name": "User"},
    )
    assert signup_resp.status_code == 201
    data = signup_resp.json()
    assert "token" in data and isinstance(data["token"], str)
    assert data["user"]["email"] == "user@example.com"
    assert data["user"]["name"] == "User"
    assert data["user"]["role"] == "fan"
    assert "id" in data["user"]
    assert "password_hash" not in data["user"]

    # Duplicate email blocked
    dup = client.post(
        "/api/auth/signup",
        json={"email": "user@example.com", "password": "password123", "name": "User 2"},
    )
    assert dup.status_code == 409

    # Login returns exact contract
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert login_resp.status_code == 200
    login_data = login_resp.json()
    assert "token" in login_data
    assert login_data["user"]["id"] == data["user"]["id"]
    assert login_data["user"]["role"] == "fan"

    # Profile endpoint requires Bearer JWT
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login_data['token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"


def test_invalid_credentials_and_missing_token(client: TestClient) -> None:
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    no_token = client.get("/api/auth/me")
    assert no_token.status_code == 401

    bad_token = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-jwt"})
    assert bad_token.status_code == 401


def test_client_cannot_escalate_role_on_signup(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": "attacker@example.com",
            "password": "password123",
            "name": "Attacker",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "fan"


def test_simulate_endpoint_enforces_admin_only(
    client: TestClient,
    fan_auth: dict,
    admin_auth: dict,
) -> None:
    unauth = client.post("/api/matches/demo/simulate")
    assert unauth.status_code == 401

    fan_attempt = client.post("/api/matches/demo/simulate", headers=fan_auth["headers"])
    assert fan_attempt.status_code == 403

    admin_ok = client.post(
        "/api/matches/demo/simulate",
        json={"count": 2},
        headers=admin_auth["headers"],
    )
    assert admin_ok.status_code == 200
    body = admin_ok.json()
    assert body["generated_count"] == 2
    assert body["latest_seq"] == 2
