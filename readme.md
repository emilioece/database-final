# database final

A FastAPI service for a room-code guessing game. Questions and the hidden answers come from `demo/professor_qa.json`. Players register, join a lobby, and submit one guess per round. The score is how close that guess is to an accepted answer.

The service uses psycopg to talk to PostgreSQL. Table definitions are in `sql/schema.sql`. The game's SQL is in `app/queries.py`.

## Setup

PostgreSQL has to be running before the schema is applied. Create a virtualenv, install the requirements, apply the schema, and load the demo.

The app reads `.env` from the project root when it starts. Shell environment variables take precedence. Copy `.env.example` to `.env` to change the database URL or `JWT_SECRET`.

The sample URL is `postgresql://app:app@localhost:5433/app`. Port 5433 matches Docker Compose. A PostgreSQL install on Windows usually listens on port 5432, so change the port in `.env` when you use that server. Set the same host, user, and password on `DATABASE_URL`, `TEST_DATABASE_URL`, and `ADMIN_DATABASE_URL`. `ADMIN_DATABASE_URL` uses the `postgres` maintenance database.

### Local PostgreSQL

Create a user that can create databases (the tests create `app_test`) and a database for the app:

```sql
CREATE USER app WITH PASSWORD 'app' CREATEDB;
CREATE DATABASE app OWNER app;
```

### Docker Compose

Optional. Requires Docker. This starts PostgreSQL 16 and publishes it on port 5433 with user `app`, password `app`, and database `app`:

```text
docker compose up -d
```

### Python

```text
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

`apply_schema` runs `sql/schema.sql` and expects empty tables, so run it once on a new database. `load_demo` is safe to run again. It creates the user `professor` with password `demo-password` when that username is new, then stores that user's answers. Load the demo before starting a lobby. If `professor` already exists, the existing password is left as it is and the answers are attached to that user.

## Run

Windows:

```text
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

macOS or Linux:

```text
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open http://127.0.0.1:8000/docs. http://127.0.0.1:8000/ redirects there.

1. Register two users with `POST /users`. A password is 8 to 72 characters and at most 72 bytes. It is stored as a hash. `date_of_birth` is optional and is not used in scoring.
2. Log each user in with `POST /login`. Send the token on later requests as `Authorization: Bearer <token>`. A missing token gets 403. An invalid token gets 401. Tokens expire after 12 hours.
3. Create a lobby as the host with `POST /lobbies`. The response includes an 8-character room code. The host is a member.
4. Join as the other user with `POST /lobbies/join` and `{"room_code": "<code>"}`. The lobby has to still be `waiting`. Joining again returns the same lobby.
5. Start the lobby as the host with `POST /lobbies/{id}/start`. This builds one round per question in the professor demo.
6. Read `GET /lobbies/{id}/round`. The response is the question only: round number, question id, and question text.
7. Submit a guess with `POST /lobbies/{id}/guesses`. Only members can guess. An exact accepted answer scores 100. A different guess scores less. A second guess in the same round is rejected.
8. Advance rounds as the host with `POST /lobbies/{id}/advance`. After the last round the status is `done`.
9. Read `GET /lobbies/{id}/scores`. Each row is a member and the sum of that member's guess scores, sorted by username.

## Tests

With Postgres running and `TEST_DATABASE_URL` reachable:

```text
.venv\Scripts\python -m pytest
```

On macOS or Linux, use `.venv/bin/python -m pytest`. The tests drop and recreate the test database named in `TEST_DATABASE_URL`.

## Scoring

`score_guess` in `app/scoring.py` returns 100 when the guess matches an accepted `Answers` row after lowercasing and collapsing whitespace. Any other guess gets a lower score from character similarity. That number is stored on the `Guesses` row for the round. Replacing `score_guess` with an embedding comparison keeps the same score column.
