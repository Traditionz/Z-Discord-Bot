from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from database.connection import Database
from database.currency_repository import CurrencyRepository
from services.currency_service import CurrencyService


@pytest.fixture
def currency(tmp_path: Path) -> CurrencyService:
    database = Database(tmp_path / "bank.db")
    return CurrencyService(CurrencyRepository(database))


def test_new_user_starts_at_zero(currency: CurrencyService) -> None:
    assert currency.get_balance("user-1") == 0


def test_adjust_balance_round_trip(currency: CurrencyService) -> None:
    currency.repository.adjust_balance("user-1", 12.5)
    assert currency.get_balance("user-1") == 12.5


def test_create_user_is_idempotent(currency: CurrencyService) -> None:
    currency.ensure_user("user-1")
    currency.ensure_user("user-1")
    assert currency.get_balance("user-1") == 0


def test_leaderboard_orders_highest_first(currency: CurrencyService) -> None:
    currency.repository.adjust_balance("low", 1)
    currency.repository.adjust_balance("high", 50)
    currency.repository.adjust_balance("mid", 10)
    top = currency.repository.get_top_balances(2)
    assert top[0][0] == "high"
    assert top[1][0] == "mid"


def test_leaderboard_embed_empty(currency: CurrencyService) -> None:
    embed = currency.build_leaderboard_embed(5)
    assert "No one has earned" in (embed.description or "")


def test_award_coins_updates_balance(currency: CurrencyService) -> None:
    user = SimpleNamespace(id=99, mention="<@99>", display_name="Tester")
    embed = currency.award_coins(user, amount=50)  # type: ignore[arg-type]
    assert currency.get_balance(99) == 50
    assert "50" in (embed.description or "")


def test_admin_adjust_rejects_non_finite(currency: CurrencyService) -> None:
    embed = currency.admin_adjust("user-1", float("nan"))
    assert embed.colour is not None
    assert currency.repository.user_exists("user-1") is False


def test_format_amount_uses_currency_name(currency: CurrencyService) -> None:
    assert currency.format_amount(3) == "3 coins"
