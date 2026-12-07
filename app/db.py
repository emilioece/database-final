import os
from pathlib import Path

import psycopg
from psycopg import Connection
from psycopg.rows import namedtuple_row

_DEFAULT_URL = "postgresql://app:app@localhost:5433/app"


def load_env(path: Path | None = None) -> None:
    env_path = path or Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or key in os.environ:
            continue
        os.environ[key] = value.strip().strip('"').strip("'")


def _url(name: str, default: str) -> str:
    return os.environ.get(name, default)


def database_url() -> str:
    return _url("DATABASE_URL", _DEFAULT_URL)


def test_database_url() -> str:
    return _url("TEST_DATABASE_URL", "postgresql://app:app@localhost:5433/app_test")


def admin_database_url() -> str:
    return _url("ADMIN_DATABASE_URL", "postgresql://app:app@localhost:5433/postgres")


def connect(url: str | None = None) -> Connection:
    # namedtuple rows keep column names (row.user_id) available to callers.
    return psycopg.connect(url or database_url(), row_factory=namedtuple_row)


load_env()
