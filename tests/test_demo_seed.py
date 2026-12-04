import json
from pathlib import Path

from app.passwords import verify_password
from scripts.load_demo import load_demo

DEMO_PATH = Path(__file__).resolve().parents[1] / "demo" / "professor_qa.json"


def _expected_counts():
    demo = json.loads(DEMO_PATH.read_text(encoding="utf-8"))
    questions = sum(len(topic["questions"]) for topic in demo["topics"])
    answers = sum(
        len(item["answers"])
        for topic in demo["topics"]
        for item in topic["questions"]
    )
    return demo, questions, answers


def test_loading_twice_does_not_duplicate_rows(db):
    demo, questions, answers = _expected_counts()
    load_demo(db, DEMO_PATH)
    load_demo(db, DEMO_PATH)

    professors = db.execute(
        "SELECT COUNT(*) FROM Users WHERE username = %s",
        (demo["professor_username"],),
    ).fetchone()[0]
    stored_questions = db.execute("SELECT COUNT(*) FROM Questions").fetchone()[0]
    stored_answers = db.execute("SELECT COUNT(*) FROM Answers").fetchone()[0]

    assert professors == 1
    assert stored_questions == questions
    assert stored_answers == answers


def test_professor_password_is_stored_as_a_hash(db):
    demo, _, _ = _expected_counts()
    load_demo(db, DEMO_PATH)
    stored = db.execute(
        "SELECT password_hash FROM Users WHERE username = %s",
        (demo["professor_username"],),
    ).fetchone()[0]
    assert stored != demo["professor_password"]
    assert verify_password(demo["professor_password"], stored)
