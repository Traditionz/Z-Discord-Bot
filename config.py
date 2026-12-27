"""Central configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

LOCAL_ENVIRONMENTS = frozenset({"local", "dev", "development"})


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    bot_env: str
    database_path: Path
    lavalink_host: str
    lavalink_port: int
    lavalink_password: str
    command_prefix: str = "."
    owner_id: int | None = None
    default_music_volume: int = 25
    max_music_volume: int = 75
    currency_name: str = "coins"


def _env_int(name: str, default: str) -> int:
    raw = os.getenv(name, default).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer, got {raw!r}") from exc


def _resolve_discord_token(bot_env: str) -> str:
    """Pick the Discord token for the current environment.

    - local/dev: prefer DISCORD_DEV_TOKEN, fall back to DISCORD_TOKEN
    - production: prefer DISCORD_TOKEN, fall back to DISCORD_DEV_TOKEN
    """
    prod_token = os.getenv("DISCORD_TOKEN", "").strip()
    dev_token = os.getenv("DISCORD_DEV_TOKEN", "").strip()

    if bot_env in LOCAL_ENVIRONMENTS:
        token = dev_token or prod_token
        if not token:
            raise RuntimeError(
                "Missing Discord token for local use. Set DISCORD_DEV_TOKEN "
                "(recommended) or DISCORD_TOKEN in .env"
            )
        return token

    token = prod_token or dev_token
    if not token:
        raise RuntimeError("Missing Discord token for production. Set DISCORD_TOKEN in .env")
    return token


def _resolve_owner_id() -> int | None:
    """Optional override; when unset, discord.py uses the application owner."""
    raw = os.getenv("OWNER_ID", "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"OWNER_ID must be an integer, got {raw!r}") from exc


def load_settings() -> Settings:
    bot_env = os.getenv("BOT_ENV", "local").strip().lower()
    database_path = Path(os.getenv("DATABASE_PATH", "data/zibot.db"))

    max_music_volume = max(0, min(100, _env_int("MAX_MUSIC_VOLUME", "75")))
    currency_name = os.getenv("CURRENCY_NAME", "coins").strip() or "coins"

    return Settings(
        discord_token=_resolve_discord_token(bot_env),
        bot_env=bot_env,
        database_path=database_path,
        lavalink_host=os.getenv("LAVALINK_HOST", "127.0.0.1").strip() or "127.0.0.1",
        lavalink_port=_env_int("LAVALINK_PORT", "433"),
        lavalink_password=os.getenv("LAVALINK_PASSWORD", "youshallnotpass"),
        command_prefix=os.getenv("COMMAND_PREFIX", ".") or ".",
        owner_id=_resolve_owner_id(),
        default_music_volume=max(
            0,
            min(max_music_volume, _env_int("DEFAULT_MUSIC_VOLUME", "25")),
        ),
        max_music_volume=max_music_volume,
        currency_name=currency_name,
    )


settings = load_settings()
