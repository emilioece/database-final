import json

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from app.main import app
from scripts.load_demo import load_demo


def _client(monkeypatch, database_url):
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    return TestClient(app)


def _register(client, username):
    created = client.post(
        "/users",
        json={"username": username, "password": "lobby-pass"},
    )
    assert created.status_code == 201
    logged_in = client.post(
        "/login",
        json={"username": username, "password": "lobby-pass"},
    )
    assert logged_in.status_code == 200
    return {"Authorization": f"Bearer {logged_in.json()['access_token']}"}


def test_players_guess_a_hidden_answer_and_the_scoreboard_matches_stored_scores(
    monkeypatch, database_url
):
    with psycopg.connect(database_url) as conn:
        load_demo(conn)

    client = _client(monkeypatch, database_url)
    host = _register(client, "lobby-host")
    guest = _register(client, "lobby-guest")
    outsider = _register(client, "lobby-outsider")

    missing = client.post(
        "/lobbies/join",
        headers=guest,
        json={"room_code": "ZZZZZZZZ"},
    )
    assert missing.status_code == 404

    created = client.post("/lobbies", headers=host)
    assert created.status_code == 201
    lobby_id = created.json()["lobby_id"]
    room_code = created.json()["room_code"]
    assert len(room_code) == 8

    joined = client.post(
        "/lobbies/join",
        headers=guest,
        json={"room_code": room_code},
    )
    assert joined.status_code == 200
    assert joined.json()["lobby_id"] == lobby_id

    guest_start = client.post(f"/lobbies/{lobby_id}/start", headers=guest)
    assert guest_start.status_code == 403
    started = client.post(f"/lobbies/{lobby_id}/start", headers=host)
    assert started.status_code == 200
    assert started.json()["status"] == "playing"

    current = client.get(f"/lobbies/{lobby_id}/round", headers=host)
    assert current.status_code == 200
    body = current.json()
    assert set(body) == {"round_number", "question_id", "question"}
    with get_engine(database_url).connect() as conn:
        answers = conn.execute(
            text(
                """
                SELECT answer_text FROM Answers
                WHERE question_id = :question_id
                """
            ),
            {"question_id": body["question_id"]},
        ).scalars()
        visible = json.dumps(body).lower()
        for answer in answers:
            assert answer.lower() not in visible

    blocked = client.post(
        f"/lobbies/{lobby_id}/guesses",
        headers=outsider,
        json={"guess_text": "atomicity"},
    )
    assert blocked.status_code == 403

    exact = client.post(
        f"/lobbies/{lobby_id}/guesses",
        headers=host,
        json={"guess_text": "Atomicity"},
    )
    assert exact.status_code == 201
    assert exact.json()["score"] == 100
    assert "answer" not in exact.json()

    again = client.post(
        f"/lobbies/{lobby_id}/guesses",
        headers=host,
        json={"guess_text": "Atomicity"},
    )
    assert again.status_code == 409

    other = client.post(
        f"/lobbies/{lobby_id}/guesses",
        headers=guest,
        json={"guess_text": "database"},
    )
    assert other.status_code == 201
    assert other.json()["score"] < 100

    guest_advance = client.post(f"/lobbies/{lobby_id}/advance", headers=guest)
    assert guest_advance.status_code == 403

    seen = []
    finished = None
    for _ in range(6):
        advanced = client.post(f"/lobbies/{lobby_id}/advance", headers=host)
        assert advanced.status_code == 200
        finished = advanced.json()
        if finished["status"] == "done":
            break
        seen.append(finished["current_round"])
    assert finished["status"] == "done"
    assert seen == [2, 3, 4]

    scores = client.get(f"/lobbies/{lobby_id}/scores", headers=guest)
    assert scores.status_code == 200
    by_user = {row["user_id"]: row["score"] for row in scores.json()}
    with get_engine(database_url).connect() as conn:
        stored = conn.execute(
            text(
                """
                SELECT user_id, COALESCE(SUM(score), 0) AS score
                FROM Guesses
                WHERE lobby_id = :lobby_id
                GROUP BY user_id
                """
            ),
            {"lobby_id": lobby_id},
        )
        for row in stored:
            assert by_user[row.user_id] == pytest.approx(float(row.score))
