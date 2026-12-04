from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from app.main import app
from app.tokens import read_token


def _client(monkeypatch, database_url):
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    return TestClient(app)


def test_register_stores_a_hash_and_login_rejects_a_wrong_password(
    monkeypatch, database_url
):
    client = _client(monkeypatch, database_url)
    created = client.post(
        "/users",
        json={"username": "ada", "password": "correct-password"},
    )
    assert created.status_code == 201
    assert "password" not in created.json()
    assert "password_hash" not in created.json()

    with get_engine(database_url).connect() as conn:
        stored = conn.execute(
            text("SELECT password_hash FROM Users WHERE username = :username"),
            {"username": "ada"},
        ).scalar_one()
    assert stored != "correct-password"

    logged_in = client.post(
        "/login",
        json={"username": "ada", "password": "correct-password"},
    )
    assert logged_in.status_code == 200
    body = logged_in.json()
    assert body["token_type"] == "bearer"
    assert read_token(body["access_token"]) == created.json()["user_id"]
    assert "password" not in body

    rejected = client.post(
        "/login",
        json={"username": "ada", "password": "wrong-password"},
    )
    assert rejected.status_code == 401
    assert "access_token" not in rejected.json()


def test_duplicate_username_is_rejected(monkeypatch, database_url):
    client = _client(monkeypatch, database_url)
    first = client.post(
        "/users",
        json={"username": "grace", "password": "correct-password"},
    )
    second = client.post(
        "/users",
        json={"username": "grace", "password": "another-password"},
    )
    assert first.status_code == 201
    assert second.status_code == 409
