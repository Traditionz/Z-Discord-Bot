"""Business logic for awarding and querying user balances."""

from __future__ import annotations

import math
import random

import discord

from config import settings
from database.currency_repository import CurrencyRepository
from helpers.embeds import Colors, EmbedBuilder


class CurrencyService:
    """Coordinates currency operations and user-facing embeds."""

    _MEDALS = ("🥇", "🥈", "🥉")

    def __init__(self, repository: CurrencyRepository) -> None:
        self.repository = repository

    @property
    def currency_name(self) -> str:
        return settings.currency_name

    def format_amount(self, amount: float | int) -> str:
        return f"{amount:g} {self.currency_name}"

    @classmethod
    def _rank_label(cls, rank: int) -> str:
        if 1 <= rank <= len(cls._MEDALS):
            return cls._MEDALS[rank - 1]
        return f"`#{rank}`"

    @staticmethod
    def _user_id(user: discord.abc.User | str | int) -> str:
        return str(getattr(user, "id", user))

    def ensure_user(self, user: discord.abc.User | str | int) -> None:
        self.repository.create_user(self._user_id(user))

    def get_balance(self, user: discord.abc.User | str | int) -> float:
        user_id = self._user_id(user)
        self.ensure_user(user_id)
        return self.repository.get_balance(user_id)

    def build_balance_embed(
        self, user: discord.abc.User | str | int, *, title: str | None = None
    ) -> discord.Embed:
        user_id = self._user_id(user)
        balance = self.get_balance(user_id)

        if isinstance(user, discord.abc.User):
            heading = title or f"{user.display_name}'s balance"
        else:
            heading = title or f"{user_id}'s balance"

        return (
            EmbedBuilder(title=heading, color=Colors.GOLD)
            .add_field(name="Balance", value=self.format_amount(balance), inline=False)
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
            EmbedBuilder(title="Reward", color=Colors.SUCCESS)
            .set_description(f"{user.mention} has been awarded **{self.format_amount(awarded)}**!")
            .add_field(name="New balance", value=self.format_amount(new_balance))
            .build()
        )

    def admin_adjust(self, user_id: str | int, amount: float) -> discord.Embed:
        if not math.isfinite(amount):
            return (
                EmbedBuilder(title="Admin balance adjustment", color=Colors.ERROR)
                .set_description("Amount must be a finite number.")
                .build()
            )
        user_key = self._user_id(user_id)
        new_balance = self.repository.adjust_balance(user_key, amount)
        return (
            EmbedBuilder(title="Admin balance adjustment", color=Colors.WARNING)
            .set_description(f"Adjusted `{user_key}` by **{self.format_amount(amount)}**.")
            .add_field(name="New balance", value=self.format_amount(new_balance))
            .build()
        )

    def build_leaderboard_embed(self, limit: int) -> discord.Embed:
        """Build a top-balances embed for up to ``limit`` users (1-10)."""
        clamped = max(1, min(10, limit))
        entries = self.repository.get_top_balances(clamped)
        shown = len(entries)
        label = self.currency_name.title()

        builder = EmbedBuilder(
            title=f"🏆 {label} Leaderboard",
            color=Colors.GOLD,
        )

        if not entries:
            return builder.set_description(f"No one has earned {self.currency_name} yet.").build()

        lines = [
            f"{self._rank_label(index)} <@{user_id}> — **{self.format_amount(balance)}**"
            for index, (user_id, balance) in enumerate(entries, start=1)
        ]
        builder.set_description("\n".join(lines))

        if shown < clamped:
            builder.set_footer(f"Showing all {shown} player{'s' if shown != 1 else ''}")
        else:
            builder.set_footer(f"Top {shown}")

        return builder.build()
