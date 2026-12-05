from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

from app.deps import current_user_id, get_conn
from app.queries import (
    accepted_answers,
    add_member,
    current_round,
    find_lobby,
    find_lobby_by_code,
    find_user_by_username,
    has_guess,
    insert_guess,
    insert_lobby,
    insert_round,
    is_member,
    mark_lobby_done,
    mark_lobby_playing,
    max_round,
    question_ids_for_author,
    scoreboard,
    set_current_round,
)
from app.rooms import new_room_code
from app.scoring import score_guess

router = APIRouter()
PROFESSOR_USERNAME = "professor"


class JoinRequest(BaseModel):
    room_code: str = Field(min_length=8, max_length=8)


class GuessRequest(BaseModel):
    guess_text: str = Field(min_length=1, max_length=255)


def _lobby_or_404(conn: Connection, lobby_id: int):
    lobby = find_lobby(conn, lobby_id)
    if lobby is None:
        raise HTTPException(status_code=404, detail="lobby not found")
    return lobby


def _require_member(conn: Connection, lobby_id: int, user_id: int) -> None:
    if not is_member(conn, lobby_id, user_id):
        raise HTTPException(status_code=403, detail="not a member of this lobby")


@router.post("/lobbies", status_code=201)
def create_lobby(
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    for _ in range(5):
        room_code = new_room_code()
        try:
            with conn.transaction():
                lobby_id = insert_lobby(conn, room_code, user_id)
        except UniqueViolation:
            continue
        add_member(conn, lobby_id, user_id)
        return {"lobby_id": lobby_id, "room_code": room_code, "status": "waiting"}
    raise HTTPException(status_code=500, detail="could not allocate a room code")


@router.post("/lobbies/join")
def join_lobby(
    body: JoinRequest,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    lobby = find_lobby_by_code(conn, body.room_code)
    if lobby is None:
        raise HTTPException(status_code=404, detail="lobby not found")
    if not is_member(conn, lobby.lobby_id, user_id):
        if lobby.status != "waiting":
            raise HTTPException(status_code=409, detail="lobby is not open")
        add_member(conn, lobby.lobby_id, user_id)
    return {
        "lobby_id": lobby.lobby_id,
        "room_code": lobby.room_code,
        "status": lobby.status,
    }


@router.post("/lobbies/{lobby_id}/start")
def start_lobby(
    lobby_id: int,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    lobby = _lobby_or_404(conn, lobby_id)
    if lobby.host_user_id != user_id:
        raise HTTPException(status_code=403, detail="only the host can start")
    if lobby.status != "waiting":
        raise HTTPException(status_code=409, detail="lobby has already started")
    professor = find_user_by_username(conn, PROFESSOR_USERNAME)
    if professor is None:
        raise HTTPException(status_code=409, detail="professor demo is not loaded")
    question_ids = question_ids_for_author(conn, professor.user_id)
    if not question_ids:
        raise HTTPException(status_code=409, detail="professor demo is not loaded")
    for round_number, question_id in enumerate(question_ids, start=1):
        insert_round(
            conn, lobby_id, question_id, round_number, professor.user_id
        )
    mark_lobby_playing(conn, lobby_id)
    return {"lobby_id": lobby_id, "status": "playing", "current_round": 1}


@router.get("/lobbies/{lobby_id}/round")
def get_round(
    lobby_id: int,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    lobby = _lobby_or_404(conn, lobby_id)
    _require_member(conn, lobby_id, user_id)
    if lobby.status != "playing":
        raise HTTPException(status_code=409, detail="lobby is not playing")
    row = current_round(conn, lobby_id)
    if row is None:
        raise HTTPException(status_code=409, detail="current round is missing")
    return {
        "round_number": row.round_number,
        "question_id": row.question_id,
        "question": row.question,
    }


@router.post("/lobbies/{lobby_id}/guesses", status_code=201)
def guess(
    lobby_id: int,
    body: GuessRequest,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    lobby = _lobby_or_404(conn, lobby_id)
    _require_member(conn, lobby_id, user_id)
    if lobby.status != "playing":
        raise HTTPException(status_code=409, detail="lobby is not playing")
    if has_guess(conn, lobby_id, lobby.current_round, user_id):
        raise HTTPException(status_code=409, detail="already guessed this round")
    row = current_round(conn, lobby_id)
    if row is None:
        raise HTTPException(status_code=409, detail="current round is missing")
    answers = accepted_answers(conn, row.question_id, row.target_user_id)
    score = score_guess(body.guess_text, answers)
    try:
        guess_id = insert_guess(
            conn,
            lobby_id,
            user_id,
            row.question_id,
            row.round_number,
            body.guess_text,
            score,
        )
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="already guessed this round") from None
    return {"guess_id": guess_id, "score": score}


@router.post("/lobbies/{lobby_id}/advance")
def advance(
    lobby_id: int,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    lobby = _lobby_or_404(conn, lobby_id)
    if lobby.host_user_id != user_id:
        raise HTTPException(status_code=403, detail="only the host can advance")
    if lobby.status != "playing":
        raise HTTPException(status_code=409, detail="lobby is not playing")
    if lobby.current_round < max_round(conn, lobby_id):
        nxt = lobby.current_round + 1
        set_current_round(conn, lobby_id, nxt)
        return {"status": "playing", "current_round": nxt}
    mark_lobby_done(conn, lobby_id)
    return {"status": "done", "current_round": lobby.current_round}


@router.get("/lobbies/{lobby_id}/scores")
def get_scores(
    lobby_id: int,
    conn: Connection = Depends(get_conn),
    user_id: int = Depends(current_user_id),
):
    _lobby_or_404(conn, lobby_id)
    _require_member(conn, lobby_id, user_id)
    return [
        {
            "user_id": row.user_id,
            "username": row.username,
            "score": float(row.score),
        }
        for row in scoreboard(conn, lobby_id)
    ]
