from pathlib import Path

import psycopg
from psycopg import ClientCursor

from app.db import database_url

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"


def apply_schema(conn) -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.execute(schema)


def main() -> None:
    with psycopg.connect(database_url(), cursor_factory=ClientCursor) as conn:
        apply_schema(conn)


if __name__ == "__main__":
    main()
