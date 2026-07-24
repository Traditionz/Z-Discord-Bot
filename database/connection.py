"""SQLite connection helper.

We keep raw sqlite3 here instead of SQLAlchemy because the bot only uses a
single simple table. SQLAlchemy would add dependency weight without meaningful
benefit at this scale.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Database:
    """Small wrapper around sqlite3 with schema bootstrapping."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._init_schema()

    def _init_schema(self) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS Bank (
                    id TEXT PRIMARY KEY,
                    balance REAL NOT NULL DEFAULT 0
                )
                """
            )

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()
