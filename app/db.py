import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.config import get_settings


def _database_path() -> Path:
    database_url = get_settings().database_url
    if not database_url.startswith("sqlite:///"):
        raise ValueError("Only sqlite:/// URLs are supported for this MVP.")
    return Path(database_url.replace("sqlite:///", "", 1))


def init_db() -> None:
    db_path = _database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS food_cache (
                query TEXT PRIMARY KEY,
                response_json TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()


@contextmanager
def get_connection():
    db_path = _database_path()
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
    finally:
        connection.close()


def get_cached_food(query: str) -> dict[str, Any] | None:
    max_age = datetime.now(timezone.utc) - timedelta(hours=get_settings().cache_ttl_hours)
    with get_connection() as connection:
        row = connection.execute(
            "SELECT response_json, created_at FROM food_cache WHERE query = ?",
            (query.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    created_at = datetime.fromisoformat(row["created_at"])
    if created_at < max_age:
        return None
    return json.loads(row["response_json"])


def set_cached_food(query: str, payload: dict[str, Any], source: str = "openfoodfacts") -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO food_cache (query, response_json, source, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(query) DO UPDATE SET
                response_json = excluded.response_json,
                source = excluded.source,
                created_at = excluded.created_at
            """,
            (
                query.strip().lower(),
                json.dumps(payload),
                source,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        connection.commit()
