"""Persistence layer for the currency system."""

from __future__ import annotations

from database.connection import Database


class CurrencyRepository:
    """Data access for the Bank table."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def user_exists(self, user_id: str) -> bool:
        with self.database.connection() as conn:
            row = conn.execute("SELECT id FROM Bank WHERE id = ?", (user_id,)).fetchone()
        return row is not None

    def get_balance(self, user_id: str) -> float:
        with self.database.connection() as conn:
            row = conn.execute("SELECT balance FROM Bank WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise LookupError(f"No account found for user {user_id}")
        return float(row["balance"])

    def create_user(self, user_id: str) -> None:
        if self.user_exists(user_id):
            return

        with self.database.connection() as conn:
            conn.execute("INSERT INTO Bank (id, balance) VALUES (?, ?)", (user_id, 0))

    def adjust_balance(self, user_id: str, amount: float) -> float:
        """Add amount to balance and return the new balance."""
        self.create_user(user_id)
        with self.database.connection() as conn:
            conn.execute(
                "UPDATE Bank SET balance = balance + ? WHERE id = ?",
                (amount, user_id),
            )
            row = conn.execute("SELECT balance FROM Bank WHERE id = ?", (user_id,)).fetchone()
        return float(row["balance"])
