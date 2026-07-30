from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "data" / "conversations.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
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
        ensure_column(connection, "conversations", "owner_user_id", "TEXT")
        ensure_column(connection, "conversations", "owner_guest_id", "TEXT")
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
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('parent', 'child')),
                display_name TEXT NOT NULL,
                disabled INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        ensure_column(connection, "usage_events", "owner_user_id", "TEXT")
        ensure_column(connection, "usage_events", "owner_guest_id", "TEXT")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS guests (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                expires_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id_hash TEXT PRIMARY KEY,
                user_id TEXT,
                guest_id TEXT,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (guest_id) REFERENCES guests(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS token_usage_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                guest_id TEXT,
                model TEXT NOT NULL DEFAULT '',
                prompt_tokens INTEGER NOT NULL DEFAULT 0,
                completion_tokens INTEGER NOT NULL DEFAULT 0,
                total_tokens INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_conversations_owner_user ON conversations(owner_user_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_conversations_owner_guest ON conversations(owner_guest_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_token_usage_guest_time ON token_usage_events(guest_id, created_at)")


def ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    columns = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    if any(column[1] == column_name for column in columns):
        return
    connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def create_conversation(
    conversation_id: str,
    mode: str,
    title: str,
    owner_user_id: str | None = None,
    owner_guest_id: str | None = None,
) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO conversations (id, mode, title, summary, owner_user_id, owner_guest_id) VALUES (?, ?, ?, '', ?, ?)",
            (conversation_id, mode, title, owner_user_id, owner_guest_id),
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


def add_usage_minutes(
    minutes: int = 1, owner_user_id: str | None = None, owner_guest_id: str | None = None
) -> int:
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO usage_events (minutes, owner_user_id, owner_guest_id) VALUES (?, ?, ?)",
            (minutes, owner_user_id, owner_guest_id),
        )
        row = connection.execute(
            """
            SELECT COALESCE(SUM(minutes), 0) AS minutes
            FROM usage_events
            WHERE event_date = DATE('now', 'localtime')
              AND ((owner_user_id = ? AND ? IS NOT NULL) OR (owner_guest_id = ? AND ? IS NOT NULL))
            """
            ,
            (owner_user_id, owner_user_id, owner_guest_id, owner_guest_id),
        ).fetchone()
    return int(row["minutes"])


def get_today_usage_minutes(
    owner_user_id: str | None = None, owner_guest_id: str | None = None
) -> int:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COALESCE(SUM(minutes), 0) AS minutes
            FROM usage_events
            WHERE event_date = DATE('now', 'localtime')
              AND ((owner_user_id = ? AND ? IS NOT NULL) OR (owner_guest_id = ? AND ? IS NOT NULL))
            """
            ,
            (owner_user_id, owner_user_id, owner_guest_id, owner_guest_id),
        ).fetchone()
    return int(row["minutes"])


def list_conversations(
    owner_user_id: str | None = None,
    owner_guest_id: str | None = None,
    parent_view: bool = False,
) -> list[dict[str, Any]]:
    with get_connection() as connection:
        if parent_view:
            rows = connection.execute(
                """
                SELECT c.id, c.mode, c.title, c.summary, c.created_at, c.updated_at,
                       COALESCE(u.display_name, CASE WHEN c.owner_guest_id IS NOT NULL THEN 'Guest' ELSE 'Legacy' END) AS owner_name
                FROM conversations c
                LEFT JOIN users u ON u.id = c.owner_user_id
                ORDER BY c.updated_at DESC LIMIT 200
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, mode, title, summary, created_at, updated_at
                FROM conversations
                WHERE (owner_user_id = ? AND ? IS NOT NULL)
                   OR (owner_guest_id = ? AND ? IS NOT NULL)
                ORDER BY updated_at DESC LIMIT 50
                """,
                (owner_user_id, owner_user_id, owner_guest_id, owner_guest_id),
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


def conversation_belongs_to(
    conversation_id: str, owner_user_id: str | None, owner_guest_id: str | None
) -> bool:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT 1 FROM conversations
            WHERE id = ? AND ((owner_user_id = ? AND ? IS NOT NULL) OR (owner_guest_id = ? AND ? IS NOT NULL))
            """,
            (conversation_id, owner_user_id, owner_user_id, owner_guest_id, owner_guest_id),
        ).fetchone()
    return row is not None


def count_conversations(owner_user_id: str | None, owner_guest_id: str | None) -> int:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COUNT(*) AS count FROM conversations
            WHERE (owner_user_id = ? AND ? IS NOT NULL) OR (owner_guest_id = ? AND ? IS NOT NULL)
            """,
            (owner_user_id, owner_user_id, owner_guest_id, owner_guest_id),
        ).fetchone()
    return int(row["count"])


def delete_conversation(conversation_id: str) -> bool:
    with get_connection() as connection:
        connection.execute("DELETE FROM learning_states WHERE conversation_id = ?", (conversation_id,))
        connection.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        cursor = connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    return cursor.rowcount > 0


def create_user(username: str, password_hash: str, role: str, display_name: str) -> str:
    user_id = str(uuid.uuid4())
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO users (id, username, password_hash, role, display_name) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, password_hash, role, display_name),
        )
    return user_id


def has_parent_user() -> bool:
    with get_connection() as connection:
        return connection.execute("SELECT 1 FROM users WHERE role = 'parent' LIMIT 1").fetchone() is not None


def find_user_by_username(username: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT id, username, password_hash, role, display_name, disabled FROM users WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()
    return dict(row) if row else None


def create_guest(expires_at: str) -> str:
    guest_id = str(uuid.uuid4())
    with get_connection() as connection:
        connection.execute("INSERT INTO guests (id, expires_at) VALUES (?, ?)", (guest_id, expires_at))
    return guest_id


def create_session(id_hash: str, user_id: str | None, guest_id: str | None, expires_at: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO sessions (id_hash, user_id, guest_id, expires_at) VALUES (?, ?, ?, ?)",
            (id_hash, user_id, guest_id, expires_at),
        )


def delete_session(id_hash: str) -> None:
    with get_connection() as connection:
        connection.execute("DELETE FROM sessions WHERE id_hash = ?", (id_hash,))


def touch_session(id_hash: str) -> None:
    with get_connection() as connection:
        connection.execute("UPDATE sessions SET last_seen_at = CURRENT_TIMESTAMP WHERE id_hash = ?", (id_hash,))


def get_session_principal(id_hash: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT s.user_id, s.guest_id,
                   CASE WHEN s.guest_id IS NOT NULL THEN 'guest' ELSE u.role END AS role,
                   CASE WHEN s.guest_id IS NOT NULL THEN 'guest' ELSE u.username END AS username,
                   CASE WHEN s.guest_id IS NOT NULL THEN 'Guest' ELSE u.display_name END AS display_name
            FROM sessions s LEFT JOIN users u ON u.id = s.user_id
            LEFT JOIN guests g ON g.id = s.guest_id
            WHERE s.id_hash = ? AND s.expires_at > CURRENT_TIMESTAMP
              AND (s.guest_id IS NOT NULL OR u.disabled = 0)
              AND (s.user_id IS NOT NULL OR g.expires_at > CURRENT_TIMESTAMP)
            """,
            (id_hash,),
        ).fetchone()
    return dict(row) if row else None


def add_token_usage(
    user_id: str | None,
    guest_id: str | None,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
) -> None:
    if not user_id and not guest_id:
        return
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO token_usage_events
            (user_id, guest_id, model, prompt_tokens, completion_tokens, total_tokens)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, guest_id, model, prompt_tokens, completion_tokens, total_tokens),
        )


def guest_tokens_last_24h(guest_id: str | None = None) -> int:
    with get_connection() as connection:
        if guest_id:
            row = connection.execute(
                "SELECT COALESCE(SUM(total_tokens), 0) AS total FROM token_usage_events WHERE guest_id = ? AND created_at >= datetime('now', '-24 hours')",
                (guest_id,),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT COALESCE(SUM(total_tokens), 0) AS total FROM token_usage_events WHERE guest_id IS NOT NULL AND created_at >= datetime('now', '-24 hours')"
            ).fetchone()
    return int(row["total"])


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
