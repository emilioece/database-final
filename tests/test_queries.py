from sqlalchemy import text

from app.db import get_engine
from app.queries import count_users, get_guess_text, insert_guess


def test_hostile_guess_text_is_stored_as_data(database_url):
    payload = "'; DROP TABLE Users;--"
    engine = get_engine(database_url)
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            user_id = conn.execute(
                text(
                    """
                    INSERT INTO Users (username, password_hash)
                    VALUES (:username, :password_hash)
                    RETURNING user_id
                    """
                ),
                {"username": "host", "password_hash": "hash"},
            ).scalar_one()
            topic_id = conn.execute(
                text(
                    """
                    INSERT INTO Topics (topic_name)
                    VALUES (:topic_name)
                    RETURNING topic_id
                    """
                ),
                {"topic_name": "Databases"},
            ).scalar_one()
            question_id = conn.execute(
                text(
                    """
                    INSERT INTO Questions (topic_id, question)
                    VALUES (:topic_id, :question)
                    RETURNING question_id
                    """
                ),
                {"topic_id": topic_id, "question": "What identifies a row?"},
            ).scalar_one()
            lobby_id = conn.execute(
                text(
                    """
                    INSERT INTO Lobby (room_code, host_user_id)
                    VALUES (:room_code, :host_user_id)
                    RETURNING lobby_id
                    """
                ),
                {"room_code": "ROOMCODE", "host_user_id": user_id},
            ).scalar_one()
            conn.execute(
                text(
                    """
                    INSERT INTO LobbyQuestions (
                        lobby_id, question_id, round_number, target_user_id
                    )
                    VALUES (
                        :lobby_id, :question_id, :round_number, :target_user_id
                    )
                    """
                ),
                {
                    "lobby_id": lobby_id,
                    "question_id": question_id,
                    "round_number": 1,
                    "target_user_id": user_id,
                },
            )
            users_before = count_users(conn)
            guess_id = insert_guess(
                conn, lobby_id, user_id, question_id, 1, payload, 0
            )
            assert get_guess_text(conn, guess_id) == payload
            assert count_users(conn) == users_before
        finally:
            transaction.rollback()
