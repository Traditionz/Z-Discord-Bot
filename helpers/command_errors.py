"""Map discord.py command errors to user-facing messages."""

from __future__ import annotations

from discord.ext import commands

from config import settings


def user_facing_command_error(error: BaseException) -> str | None:
    """Return a reply for ``error``, or ``None`` to ignore it (e.g. unknown commands)."""
    if isinstance(error, commands.CommandNotFound):
        return None

    if isinstance(error, commands.CommandOnCooldown):
        seconds = max(0.1, error.retry_after)
        return f"⏳ Slow down — try again in **{seconds:.1f}s**."

    if isinstance(error, commands.MaxConcurrencyReached):
        return "⏳ That command is already running. Please wait for it to finish."

    if isinstance(error, commands.MissingRequiredArgument):
        return (
            f"⚠️ Missing required argument: **{error.param.name}**.\n"
            f"Use `{settings.command_prefix}help <command>` for usage."
        )

    if isinstance(
        error,
        commands.BadArgument | commands.BadUnionArgument | commands.BadLiteralArgument,
    ):
        return "⚠️ I couldn't understand that argument. Check the value and try again."

    if isinstance(error, commands.TooManyArguments):
        return "⚠️ Too many arguments were provided."

    if isinstance(error, commands.NoPrivateMessage):
        return "⚠️ This command can only be used in a server."

    if isinstance(error, commands.PrivateMessageOnly):
        return "⚠️ This command can only be used in DMs."

    if isinstance(error, commands.NotOwner):
        return "🔒 This command is reserved for the bot owner."

    if isinstance(error, commands.MissingPermissions):
        perms = ", ".join(perm.replace("_", " ") for perm in error.missing_permissions)
        return f"🔒 You need **{perms}** permission(s) to do that."

    if isinstance(error, commands.BotMissingPermissions):
        perms = ", ".join(perm.replace("_", " ") for perm in error.missing_permissions)
        return f"🔒 I need **{perms}** permission(s) to do that."

    if isinstance(error, commands.DisabledCommand):
        return "⚠️ That command is currently disabled."

    if isinstance(error, commands.CheckFailure):
        return "🔒 You can't use that command here."

    if isinstance(error, commands.CommandInvokeError):
        original = error.original
        if isinstance(original, FileNotFoundError):
            return "⚠️ A required file is missing on the bot host."
        if isinstance(original, TimeoutError):
            return "⚠️ That command timed out. Try again in a moment."
        return "⚠️ Something went wrong while running that command. The error has been logged."

    return "⚠️ Something went wrong. The error has been logged."
