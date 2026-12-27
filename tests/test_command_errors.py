from __future__ import annotations

from types import SimpleNamespace

from discord.app_commands import Cooldown
from discord.ext import commands

from helpers.command_errors import user_facing_command_error


def test_unknown_command_is_silent() -> None:
    assert user_facing_command_error(commands.CommandNotFound()) is None


def test_missing_argument() -> None:
    error = commands.MissingRequiredArgument.__new__(commands.MissingRequiredArgument)
    error.param = SimpleNamespace(name="query", displayed_name="query")  # type: ignore[assignment]
    message = user_facing_command_error(error)
    assert message is not None
    assert "query" in message


def test_not_owner() -> None:
    message = user_facing_command_error(commands.NotOwner())
    assert message is not None
    assert "owner" in message.lower()


def test_guild_only() -> None:
    message = user_facing_command_error(commands.NoPrivateMessage())
    assert message is not None
    assert "server" in message.lower()


def test_invoke_file_not_found() -> None:
    error = commands.CommandInvokeError(FileNotFoundError("images/kill.gif"))
    message = user_facing_command_error(error)
    assert message is not None
    assert "file" in message.lower()


def test_cooldown() -> None:
    cooldown = Cooldown(1, 5)
    error = commands.CommandOnCooldown(cooldown, retry_after=2.5, type=commands.BucketType.default)
    message = user_facing_command_error(error)
    assert message is not None
    assert "2.5" in message
