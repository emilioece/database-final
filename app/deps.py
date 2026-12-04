from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.engine import Connection

from app.db import get_engine
from app.tokens import read_token

_bearer = HTTPBearer()


def get_conn():
    engine = get_engine()
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            yield conn
            transaction.commit()
        except Exception:
            transaction.rollback()
            raise


def current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> int:
    try:
        return read_token(credentials.credentials)
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="invalid token") from None
