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
