from sqlalchemy import text
from sqlalchemy.engine import Connection


def insert_guess(
    conn: Connection,
    lobby_id: int,
    user_id: int,
    question_id: int,
    round_number: int,
    guess_text: str,
    score: float | None,
) -> int:
    return conn.execute(
        text(
            """
            INSERT INTO Guesses (
                lobby_id, user_id, question_id, round_number, guess_text, score
            )
            VALUES (
                :lobby_id, :user_id, :question_id, :round_number, :guess_text, :score
            )
            RETURNING guess_id
            """
        ),
        {
            "lobby_id": lobby_id,
            "user_id": user_id,
            "question_id": question_id,
            "round_number": round_number,
            "guess_text": guess_text,
            "score": score,
        },
    ).scalar_one()


def get_guess_text(conn: Connection, guess_id: int) -> str:
    return conn.execute(
        text("SELECT guess_text FROM Guesses WHERE guess_id = :guess_id"),
        {"guess_id": guess_id},
    ).scalar_one()


def count_users(conn: Connection) -> int:
    return conn.execute(text("SELECT COUNT(*) FROM Users")).scalar_one()


def insert_user(
    conn: Connection,
    username: str,
    password_hash: str,
    date_of_birth,
) -> int:
    return conn.execute(
        text(
            """
            INSERT INTO Users (username, password_hash, date_of_birth)
            VALUES (:username, :password_hash, :date_of_birth)
            RETURNING user_id
            """
        ),
        {
            "username": username,
            "password_hash": password_hash,
            "date_of_birth": date_of_birth,
        },
    ).scalar_one()


def find_user_by_username(conn: Connection, username: str):
    return conn.execute(
        text(
            """
            SELECT user_id, username, password_hash
            FROM Users
            WHERE username = :username
            """
        ),
        {"username": username},
    ).one_or_none()


def insert_lobby(conn: Connection, room_code: str, host_user_id: int) -> int:
    return conn.execute(
        text(
            """
            INSERT INTO Lobby (room_code, host_user_id)
            VALUES (:room_code, :host_user_id)
            RETURNING lobby_id
            """
        ),
        {"room_code": room_code, "host_user_id": host_user_id},
    ).scalar_one()


def add_member(conn: Connection, lobby_id: int, user_id: int) -> None:
    conn.execute(
        text(
            """
            INSERT INTO LobbyUsers (lobby_id, user_id)
            VALUES (:lobby_id, :user_id)
            """
        ),
        {"lobby_id": lobby_id, "user_id": user_id},
    )


def find_lobby_by_code(conn: Connection, room_code: str):
    return conn.execute(
        text(
            """
            SELECT lobby_id, room_code, status, current_round, host_user_id
            FROM Lobby
            WHERE room_code = :room_code
            """
        ),
        {"room_code": room_code},
    ).one_or_none()


def find_lobby(conn: Connection, lobby_id: int):
    return conn.execute(
        text(
            """
            SELECT lobby_id, room_code, status, current_round, host_user_id
            FROM Lobby
            WHERE lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id},
    ).one_or_none()


def is_member(conn: Connection, lobby_id: int, user_id: int) -> bool:
    found = conn.execute(
        text(
            """
            SELECT 1 FROM LobbyUsers
            WHERE lobby_id = :lobby_id AND user_id = :user_id
            """
        ),
        {"lobby_id": lobby_id, "user_id": user_id},
    ).one_or_none()
    return found is not None


def question_ids_for_author(conn: Connection, author_user_id: int) -> list[int]:
    rows = conn.execute(
        text(
            """
            SELECT DISTINCT q.question_id
            FROM Questions q
            JOIN Answers a ON a.question_id = q.question_id
            WHERE a.author_user_id = :author_user_id
            ORDER BY q.question_id
            """
        ),
        {"author_user_id": author_user_id},
    )
    return [row.question_id for row in rows]


def insert_round(
    conn: Connection,
    lobby_id: int,
    question_id: int,
    round_number: int,
    target_user_id: int,
) -> None:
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
            "round_number": round_number,
            "target_user_id": target_user_id,
        },
    )


def mark_lobby_playing(conn: Connection, lobby_id: int) -> None:
    conn.execute(
        text(
            """
            UPDATE Lobby
            SET status = 'playing', current_round = 1
            WHERE lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id},
    )


def current_round(conn: Connection, lobby_id: int):
    return conn.execute(
        text(
            """
            SELECT lq.round_number, lq.question_id, q.question, lq.target_user_id
            FROM Lobby l
            JOIN LobbyQuestions lq
              ON lq.lobby_id = l.lobby_id
             AND lq.round_number = l.current_round
            JOIN Questions q ON q.question_id = lq.question_id
            WHERE l.lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id},
    ).one()


def accepted_answers(
    conn: Connection, question_id: int, author_user_id: int
) -> list[str]:
    rows = conn.execute(
        text(
            """
            SELECT answer_text
            FROM Answers
            WHERE question_id = :question_id
              AND author_user_id = :author_user_id
            """
        ),
        {"question_id": question_id, "author_user_id": author_user_id},
    )
    return [row.answer_text for row in rows]


def has_guess(
    conn: Connection, lobby_id: int, round_number: int, user_id: int
) -> bool:
    found = conn.execute(
        text(
            """
            SELECT 1 FROM Guesses
            WHERE lobby_id = :lobby_id
              AND round_number = :round_number
              AND user_id = :user_id
            """
        ),
        {
            "lobby_id": lobby_id,
            "round_number": round_number,
            "user_id": user_id,
        },
    ).one_or_none()
    return found is not None


def max_round(conn: Connection, lobby_id: int) -> int:
    return conn.execute(
        text(
            """
            SELECT COALESCE(MAX(round_number), 0)
            FROM LobbyQuestions
            WHERE lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id},
    ).scalar_one()


def set_current_round(conn: Connection, lobby_id: int, round_number: int) -> None:
    conn.execute(
        text(
            """
            UPDATE Lobby
            SET current_round = :round_number
            WHERE lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id, "round_number": round_number},
    )


def mark_lobby_done(conn: Connection, lobby_id: int) -> None:
    conn.execute(
        text(
            """
            UPDATE Lobby
            SET status = 'done'
            WHERE lobby_id = :lobby_id
            """
        ),
        {"lobby_id": lobby_id},
    )


def scoreboard(conn: Connection, lobby_id: int):
    return conn.execute(
        text(
            """
            SELECT u.user_id, u.username, COALESCE(SUM(g.score), 0) AS score
            FROM LobbyUsers lu
            JOIN Users u ON u.user_id = lu.user_id
            LEFT JOIN Guesses g
              ON g.lobby_id = lu.lobby_id
             AND g.user_id = lu.user_id
            WHERE lu.lobby_id = :lobby_id
            GROUP BY u.user_id, u.username
            ORDER BY u.username
            """
        ),
        {"lobby_id": lobby_id},
    ).all()
