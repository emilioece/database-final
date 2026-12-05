from collections.abc import Iterator

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from psycopg import Connection

from app.db import connect
from app.tokens import read_token

_bearer = HTTPBearer()


def get_conn() -> Iterator[Connection]:
    conn = connect()
    try:
        with conn.transaction():
            yield conn
    finally:
        conn.close()


def current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> int:
    try:
        return read_token(credentials.credentials)
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="invalid token") from None
