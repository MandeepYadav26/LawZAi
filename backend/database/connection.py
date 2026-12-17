"""Database connection manager supporting MySQL (production) and SQLite (local dev/tests)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from backend.config import settings


class DatabaseManager:
    """Manages connections and initializes local tables for users and chat history."""

    def __init__(self, sqlite_path: Path | None = None, use_mysql: bool | None = None) -> None:
        self.sqlite_path = sqlite_path or settings.sqlite_path
        self.use_mysql = settings.use_mysql if use_mysql is None else use_mysql
        self._init_storage()

    def _init_storage(self) -> None:
        if self.use_mysql:
            return
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    role TEXT NOT NULL DEFAULT 'citizen',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NULL,
                    session_id TEXT NOT NULL,
                    query_text TEXT NOT NULL,
                    normalized_query TEXT NULL,
                    detected_module TEXT NULL,
                    detected_category TEXT NULL,
                    jurisdiction_code TEXT NOT NULL DEFAULT 'India',
                    response_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
                );
                """
            )
            conn.commit()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        if self.use_mysql:
            import pymysql

            conn = pymysql.connect(
                host=settings.mysql_host,
                port=settings.mysql_port,
                user=settings.mysql_user,
                password=settings.mysql_password,
                database=settings.mysql_database,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
            try:
                yield conn
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()


_db_manager: DatabaseManager | None = None


def get_db_manager() -> DatabaseManager:
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager
