import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

def database_url() -> str:
    return os.environ.get(
        "DATABASE_URL", "postgresql://app:app@localhost:5433/app"
    )


def sqlalchemy_url(url: str) -> str:
    if url.startswith("postgresql+"):
        return url
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    raise ValueError("unsupported database url")


def get_engine(url: str | None = None) -> Engine:
    return create_engine(sqlalchemy_url(url or database_url()), pool_pre_ping=True)
