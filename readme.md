# database final

A FastAPI service for a room-code guessing game. Questions and the hidden answers come from `demo/professor_qa.json`. Players register, join a lobby, and submit one guess per round. The score is how close that guess is to an accepted answer.

Postgres is published on port 5433.

## Setup

```text
docker compose up -d
python -m venv .venv
```

Windows:

```text
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.apply_schema
.venv\Scripts\python -m scripts.load_demo
```

macOS or Linux:

```text
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m scripts.apply_schema
.venv/bin/python -m scripts.load_demo
```

The defaults in `.env.example` match this setup. Copy that file to `.env` to change the database URL or `JWT_SECRET`.

Load the demo before starting a lobby. It creates the user `professor` with password `demo-password` and that user's answers.

## Run

Windows:

```text
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

macOS or Linux:

```text
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open http://127.0.0.1:8000/docs.

1. Register two users with `POST /users`.
2. Log each user in with `POST /login` and send the bearer token on later requests.
3. Create a lobby as the host with `POST /lobbies`.
4. Join as the other user with the room code.
5. Start the lobby as the host with `POST /lobbies/{id}/start`.
6. Read `GET /lobbies/{id}/round`. The response is the question only.
7. Submit a guess with `POST /lobbies/{id}/guesses`. An exact accepted answer scores 100. A different guess scores less. A second guess in the same round is rejected.
8. Advance rounds as the host, then read `GET /lobbies/{id}/scores`.

## Tests

With Postgres running:

```text
.venv\Scripts\python -m pytest
```

On macOS or Linux, use `.venv/bin/python -m pytest`.

## Scoring

`score_guess` in `app/scoring.py` returns 100 when the guess matches an accepted answer after lowercasing and collapsing whitespace. Any other guess gets a lower score from character similarity, and that number is stored on the guess. Replacing `score_guess` with an embedding comparison keeps the same score column.
