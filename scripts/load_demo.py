import json
import os
from pathlib import Path

import psycopg

from app.passwords import hash_password

DEMO_PATH = Path(__file__).resolve().parents[1] / "demo" / "professor_qa.json"


def load_demo(conn, path: Path = DEMO_PATH) -> None:
    demo = json.loads(path.read_text(encoding="utf-8"))
    user_id = _professor_id(conn, demo["professor_username"], demo["professor_password"])
    for topic in demo["topics"]:
        topic_id = _topic_id(conn, topic["topic_name"])
        for item in topic["questions"]:
            question_id = _question_id(conn, topic_id, item["question"])
            for answer in item["answers"]:
                _ensure_answer(conn, question_id, user_id, answer)


def _professor_id(conn, username: str, password: str) -> int:
    row = conn.execute(
        "SELECT user_id FROM Users WHERE username = %s",
        (username,),
    ).fetchone()
    if row is not None:
        return row[0]
    hashed = hash_password(password)
    return conn.execute(
        """
        INSERT INTO Users (username, password_hash)
        VALUES (%s, %s)
        RETURNING user_id
        """,
        (username, hashed),
    ).fetchone()[0]


def _topic_id(conn, topic_name: str) -> int:
    row = conn.execute(
        "SELECT topic_id FROM Topics WHERE topic_name = %s",
        (topic_name,),
    ).fetchone()
    if row is not None:
        return row[0]
    return conn.execute(
        "INSERT INTO Topics (topic_name) VALUES (%s) RETURNING topic_id",
        (topic_name,),
    ).fetchone()[0]


def _question_id(conn, topic_id: int, question: str) -> int:
    row = conn.execute(
        """
        SELECT question_id FROM Questions
        WHERE topic_id = %s AND question = %s
        """,
        (topic_id, question),
    ).fetchone()
    if row is not None:
        return row[0]
    return conn.execute(
        """
        INSERT INTO Questions (topic_id, question)
        VALUES (%s, %s)
        RETURNING question_id
        """,
        (topic_id, question),
    ).fetchone()[0]


def _ensure_answer(conn, question_id: int, user_id: int, answer: str) -> None:
    row = conn.execute(
        """
        SELECT 1 FROM Answers
        WHERE question_id = %s
          AND author_user_id = %s
          AND answer_text = %s
        """,
        (question_id, user_id, answer),
    ).fetchone()
    if row is not None:
        return
    conn.execute(
        """
        INSERT INTO Answers (question_id, author_user_id, answer_text)
        VALUES (%s, %s, %s)
        """,
        (question_id, user_id, answer),
    )


def main() -> None:
    url = os.environ.get(
        "DATABASE_URL", "postgresql://app:app@localhost:5433/app"
    )
    with psycopg.connect(url) as conn:
        load_demo(conn)


if __name__ == "__main__":
    main()
