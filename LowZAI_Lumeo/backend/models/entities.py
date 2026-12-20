"""Repository classes for LowZAI users and chat history persistence."""

from __future__ import annotations

import json
from typing import Any

from backend.database.connection import DatabaseManager


class UserRepository:
    """Parameterized CRUD access for users table."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def _ph(self) -> str:
        return "%s" if self.db.use_mysql else "?"

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        ph = self._ph()
        with self.db.connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"SELECT id, full_name, email, password_hash, preferred_language, role, created_at "
                f"FROM users WHERE email = {ph}",
                (email.lower().strip(),),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        ph = self._ph()
        with self.db.connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"SELECT id, full_name, email, preferred_language, role, created_at "
                f"FROM users WHERE id = {ph}",
                (user_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def create(
        self,
        full_name: str,
        email: str,
        password_hash: str,
        preferred_language: str = "en",
    ) -> dict[str, Any]:
        ph = self._ph()
        clean_email = email.lower().strip()
        with self.db.connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO users (full_name, email, password_hash, preferred_language) "
                f"VALUES ({ph}, {ph}, {ph}, {ph})",
                (full_name.strip(), clean_email, password_hash, preferred_language),
            )
            conn.commit()
            user_id = cur.lastrowid
        created = self.get_by_id(int(user_id))
        assert created is not None
        return created


class ChatHistoryRepository:
    """Persists and retrieves user legal consultation history."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def _ph(self) -> str:
        return "%s" if self.db.use_mysql else "?"

    def save_entry(
        self,
        user_id: int | None,
        session_id: str,
        query_text: str,
        response_payload: dict[str, Any],
    ) -> int:
        ph = self._ph()
        with self.db.connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"INSERT INTO chat_history "
                f"(user_id, session_id, query_text, normalized_query, detected_module, detected_category, jurisdiction_code, response_json) "
                f"VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})",
                (
                    user_id,
                    session_id,
                    query_text,
                    response_payload.get("normalized_query"),
                    response_payload.get("module"),
                    response_payload.get("category"),
                    response_payload.get("jurisdiction", "India"),
                    json.dumps(response_payload, ensure_ascii=False),
                ),
            )
            conn.commit()
            return int(cur.lastrowid)

    def list_by_user(self, user_id: int, limit: int = 25) -> list[dict[str, Any]]:
        ph = self._ph()
        with self.db.connect() as conn:
            cur = conn.cursor()
            cur.execute(
                f"SELECT id, session_id, query_text, detected_module, detected_category, "
                f"jurisdiction_code, response_json, created_at "
                f"FROM chat_history WHERE user_id = {ph} ORDER BY id DESC LIMIT {ph}",
                (user_id, limit),
            )
            rows = cur.fetchall()
            items: list[dict[str, Any]] = []
            for row in rows:
                record = dict(row)
                raw_json = record.get("response_json")
                if isinstance(raw_json, str):
                    record["response"] = json.loads(raw_json)
                else:
                    record["response"] = raw_json
                record.pop("response_json", None)
                items.append(record)
            return items
