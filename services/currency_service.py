"""Business logic for awarding and querying coins."""

from __future__ import annotations

import random

import discord

from database.currency_repository import CurrencyRepository
from helpers.embeds import EmbedBuilder


class CurrencyService:
    """Coordinates currency operations and user-facing embeds."""

    def __init__(self, repository: CurrencyRepository) -> None:
        self.repository = repository

    @staticmethod
    def _user_id(user: discord.abc.User | str | int) -> str:
        return str(getattr(user, "id", user))

    def ensure_user(self, user: discord.abc.User | str | int) -> None:
        self.repository.create_user(self._user_id(user))

    def get_balance(self, user: discord.abc.User | str | int) -> float:
        user_id = self._user_id(user)
        self.ensure_user(user_id)
        return self.repository.get_balance(user_id)

    def build_balance_embed(self, user: discord.abc.User | str | int, *, title: str | None = None) -> discord.Embed:
        user_id = self._user_id(user)
        balance = self.get_balance(user_id)

        if isinstance(user, discord.abc.User):
            heading = title or f"{user.display_name}'s balance"
        else:
            heading = title or f"{user_id}'s balance"

        return (
            EmbedBuilder(title=heading, color=discord.Color.gold())
            .add_field(name="Balance", value=f"{balance:g} coins", inline=False)
            .build()
        )

    def award_coins(
        self,
        user: discord.abc.User,
        amount: int | None = None,
        *,
        low: int = 0,
        high: int = 50,
        random_amount: bool = False,
    ) -> discord.Embed:
        if random_amount:
            awarded = random.randint(low, high)
        else:
            awarded = amount if amount is not None else high

        new_balance = self.repository.adjust_balance(self._user_id(user), awarded)
        return (
            EmbedBuilder(color=discord.Color.green())
            .set_description(f"{user.mention} has been awarded **{awarded}** coins!")
            .add_field(name="New balance", value=f"{new_balance:g} coins")
            .build()
        )

    def admin_adjust(self, user_id: str | int, amount: float) -> discord.Embed:
        user_key = self._user_id(user_id)
        new_balance = self.repository.adjust_balance(user_key, amount)
        return (
            EmbedBuilder(title="Admin balance adjustment", color=discord.Color.orange())
            .set_description(f"Adjusted `{user_key}` by **{amount:g}** coins.")
            .add_field(name="New balance", value=f"{new_balance:g} coins")
            .build()
        )
