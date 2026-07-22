"""
SQLite-backed Persistent Project Memory Engine.
"""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger


class ProjectMemoryStore:
    """Persistent storage for project architectural decisions, bug records, and sprint context."""

    def __init__(self, db_path: Path | str = ".studioai/memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        """Initialize SQLite database tables for project memory."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,  -- Architecture, Bug, Decision, Benchmark
                    feature_name TEXT,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def record_decision(
        self,
        feature_name: str,
        key: str,
        value: str,
        category: str = "Architecture",
    ) -> None:
        """Records an architectural or engineering decision."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO memory_entries (category, feature_name, key, value, created_at) VALUES (?, ?, ?, ?, ?)",
                (category, feature_name, key, value, datetime.now(UTC).isoformat()),
            )
            conn.commit()
            logger.info(
                f"ProjectMemoryStore recorded decision [{category}]: {key} for {feature_name}"
            )

    def query_decisions(
        self, feature_name: str | None = None, category: str | None = None
    ) -> list[dict[str, Any]]:
        """Queries project decisions matching feature or category."""
        query = (
            "SELECT id, category, feature_name, key, value, created_at FROM"
            " memory_entries WHERE 1=1"
        )
        params: list[Any] = []

        if feature_name:
            query += " AND feature_name = ?"
            params.append(feature_name)
        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY id DESC"

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "id": r[0],
                    "category": r[1],
                    "feature_name": r[2],
                    "key": r[3],
                    "value": r[4],
                    "created_at": r[5],
                }
                for r in rows
            ]

    def search_memory(self, search_term: str) -> list[dict[str, Any]]:
        """Search memory entries by keyword term across key, value, feature, and category."""
        query = (
            "SELECT id, category, feature_name, key, value, created_at FROM"
            " memory_entries WHERE key LIKE ? OR value LIKE ? OR feature_name LIKE"
            " ? OR category LIKE ? ORDER BY id DESC"
        )
        param = f"%{search_term}%"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (param, param, param, param))
            rows = cursor.fetchall()
            return [
                {
                    "id": r[0],
                    "category": r[1],
                    "feature_name": r[2],
                    "key": r[3],
                    "value": r[4],
                    "created_at": r[5],
                }
                for r in rows
            ]
