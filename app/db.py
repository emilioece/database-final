import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

_engines: dict[str, Engine] = {}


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
    resolved = sqlalchemy_url(url or database_url())
    engine = _engines.get(resolved)
    if engine is None:
        engine = create_engine(resolved, pool_pre_ping=True)
        _engines[resolved] = engine
    return engine
