"""Typing helpers for the application Bot subclass."""

from __future__ import annotations

from discord.ext import commands

from services.currency_service import CurrencyService


class ZBot(commands.Bot):
    """``commands.Bot`` plus the services attached in ``main.Bot``."""

    currency: CurrencyService
