from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "data" / "conversations.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS usage_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_date TEXT NOT NULL DEFAULT (DATE('now', 'localtime')),
                minutes INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
            """
        )


def create_conversation(conversation_id: str, mode: str, title: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO conversations (id, mode, title) VALUES (?, ?, ?)",
            (conversation_id, mode, title),
        )


def add_message(conversation_id: str, role: str, content: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )
        connection.execute(
            "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conversation_id,),
        )


def add_usage_minutes(minutes: int = 1) -> int:
    with get_connection() as connection:
        connection.execute("INSERT INTO usage_events (minutes) VALUES (?)", (minutes,))
        row = connection.execute(
            """
            SELECT COALESCE(SUM(minutes), 0) AS minutes
            FROM usage_events
            WHERE event_date = DATE('now', 'localtime')
            """
        ).fetchone()
    return int(row["minutes"])


def get_today_usage_minutes() -> int:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COALESCE(SUM(minutes), 0) AS minutes
            FROM usage_events
            WHERE event_date = DATE('now', 'localtime')
            """
        ).fetchone()
    return int(row["minutes"])


def list_conversations() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, mode, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            LIMIT 50
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_messages(conversation_id: str, limit: int = 30) -> list[dict[str, str]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conversation_id, limit),
        ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
