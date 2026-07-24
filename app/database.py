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
                summary TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        ensure_column(connection, "conversations", "summary", "TEXT NOT NULL DEFAULT ''")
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
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_states (
                conversation_id TEXT PRIMARY KEY,
                mode TEXT NOT NULL DEFAULT 'math',
                current_goal TEXT NOT NULL DEFAULT '',
                pending_step TEXT NOT NULL DEFAULT '',
                completed_steps TEXT NOT NULL DEFAULT '[]',
                hint_level INTEGER NOT NULL DEFAULT 1,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                successful_attempts INTEGER NOT NULL DEFAULT 0,
                last_assessment TEXT NOT NULL DEFAULT '',
                error_type TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active',
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        ensure_column(connection, "learning_states", "pending_step", "TEXT NOT NULL DEFAULT ''")
        ensure_column(connection, "learning_states", "completed_steps", "TEXT NOT NULL DEFAULT '[]'")


def ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    columns = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    if any(column[1] == column_name for column in columns):
        return
    connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def create_conversation(conversation_id: str, mode: str, title: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO conversations (id, mode, title, summary) VALUES (?, ?, ?, '')",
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


def get_conversation_summary(conversation_id: str) -> str:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT summary FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    return str(row["summary"] if row else "")


def update_conversation_summary(conversation_id: str, summary: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "UPDATE conversations SET summary = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (summary, conversation_id),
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
            SELECT id, mode, title, summary, created_at, updated_at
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


def get_learning_state(conversation_id: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT conversation_id, mode, current_goal, pending_step, completed_steps, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at FROM learning_states WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
    return dict(row) if row else None


def save_learning_state(state: dict[str, Any]) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO learning_states (conversation_id, mode, current_goal, pending_step, completed_steps, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (
                state["conversation_id"],
                state.get("mode", "math"),
                state.get("current_goal", ""),
                state.get("pending_step", ""),
                state.get("completed_steps", "[]"),
                max(1, min(4, int(state.get("hint_level", 1)))),
                int(state.get("failed_attempts", 0)),
                int(state.get("successful_attempts", 0)),
                state.get("last_assessment", ""),
                state.get("error_type", ""),
                state.get("status", "active"),
            ),
        )


def reset_learning_state(conversation_id: str) -> None:
    save_learning_state(
        {
            "conversation_id": conversation_id,
            "mode": "math",
            "current_goal": "",
            "pending_step": "",
            "completed_steps": "[]",
            "hint_level": 1,
            "failed_attempts": 0,
            "successful_attempts": 0,
            "last_assessment": "",
            "error_type": "",
            "status": "active",
        }
    )
