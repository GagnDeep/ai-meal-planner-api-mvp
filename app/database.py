"""SQLite database setup and utilities."""
import sqlite3
from pathlib import Path
from app.config import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS food_cache (
            query TEXT PRIMARY KEY,
            response TEXT,
            cached_at TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meal_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_hash TEXT,
            response TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def cache_get(query: str) -> str | None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT response, cached_at FROM food_cache WHERE query = ?",
        (query,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return row["response"]
    return None


def cache_set(query: str, response: str):
    from datetime import datetime, timezone
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO food_cache (query, response, cached_at) VALUES (?, ?, ?)",
        (query, response, datetime.now(timezone.utc).isoformat())
    )
    conn.commit()
    conn.close()
