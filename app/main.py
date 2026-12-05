from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from psycopg import Connection
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field, field_validator

from app.deps import get_conn
from app.lobbies import router as lobby_router
from app.passwords import hash_password, verify_password
from app.queries import find_user_by_username, insert_user
from app.tokens import create_token

app = FastAPI()
app.include_router(lobby_router)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8, max_length=72)
    date_of_birth: date | None = None

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password must be at most 72 bytes")
        return value


class LoginRequest(BaseModel):
    username: str
    password: str


@app.post("/users", status_code=201)
def register(body: RegisterRequest, conn: Connection = Depends(get_conn)):
    try:
        user_id = insert_user(
            conn, body.username, hash_password(body.password), body.date_of_birth
        )
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="username already registered") from None
    return {"user_id": user_id, "username": body.username}


@app.post("/login")
def login(body: LoginRequest, conn: Connection = Depends(get_conn)):
    user = find_user_by_username(conn, body.username)
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid username or password")
    return {"access_token": create_token(user.user_id), "token_type": "bearer"}
