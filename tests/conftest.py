from pathlib import Path

import psycopg
import pytest
from psycopg import ClientCursor, sql
from psycopg.conninfo import conninfo_to_dict

from app.db import admin_database_url, test_database_url

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"
_PROTECTED = {"postgres", "template0", "template1"}


@pytest.fixture(scope="session")
def database_url():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    url = test_database_url()
    name = conninfo_to_dict(url).get("dbname")
    if not name or name in _PROTECTED:
        raise RuntimeError(f"refusing to recreate database {name!r}")
    with psycopg.connect(admin_database_url(), autocommit=True) as admin:
        admin.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                sql.Identifier(name)
            )
        )
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    with psycopg.connect(url, cursor_factory=ClientCursor) as conn:
        conn.execute(schema)
    return url


@pytest.fixture
def db(database_url):
    conn = psycopg.connect(database_url)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
