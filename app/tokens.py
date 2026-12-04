import os
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"


def create_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def read_token(token: str) -> int:
    payload = jwt.decode(token, _secret(), algorithms=[ALGORITHM])
    return int(payload["sub"])


def _secret() -> str:
    return os.environ.get("JWT_SECRET", "dev-secret")
