import os
from pathlib import Path

import psycopg
import pytest
from psycopg import ClientCursor

ADMIN_URL = os.environ.get(
    "ADMIN_DATABASE_URL", "postgresql://app:app@localhost:5433/postgres"
)
TEST_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://app:app@localhost:5433/app_test"
)
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"


@pytest.fixture(scope="session")
def database_url():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute("DROP DATABASE IF EXISTS app_test WITH (FORCE)")
        admin.execute("CREATE DATABASE app_test")
    with psycopg.connect(TEST_URL, cursor_factory=ClientCursor) as conn:
        conn.execute(schema)
    return TEST_URL


@pytest.fixture
def db(database_url):
    conn = psycopg.connect(database_url)
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()
