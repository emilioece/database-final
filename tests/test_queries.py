from app.db import connect
from app.queries import count_users, get_guess_text, insert_guess


def test_hostile_guess_text_is_stored_as_data(database_url):
    payload = "'; DROP TABLE Users;--"
    conn = connect(database_url)
    try:
        user_id = conn.execute(
            """
            INSERT INTO Users (username, password_hash)
            VALUES (%s, %s)
            RETURNING user_id
            """,
            ("host", "hash"),
        ).fetchone()[0]
        topic_id = conn.execute(
            """
            INSERT INTO Topics (topic_name)
            VALUES (%s)
            RETURNING topic_id
            """,
            ("Databases",),
        ).fetchone()[0]
        question_id = conn.execute(
            """
            INSERT INTO Questions (topic_id, question)
            VALUES (%s, %s)
            RETURNING question_id
            """,
            (topic_id, "What identifies a row?"),
        ).fetchone()[0]
        lobby_id = conn.execute(
            """
            INSERT INTO Lobby (room_code, host_user_id)
            VALUES (%s, %s)
            RETURNING lobby_id
            """,
            ("ROOMCODE", user_id),
        ).fetchone()[0]
        conn.execute(
            """
            INSERT INTO LobbyQuestions (
                lobby_id, question_id, round_number, target_user_id
            )
            VALUES (%s, %s, %s, %s)
            """,
            (lobby_id, question_id, 1, user_id),
        )
        users_before = count_users(conn)
        guess_id = insert_guess(
            conn, lobby_id, user_id, question_id, 1, payload, 0
        )
        assert get_guess_text(conn, guess_id) == payload
        assert count_users(conn) == users_before
    finally:
        conn.rollback()
        conn.close()
