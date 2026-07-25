"""Central configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    bot_env: str
    database_path: Path
    lavalink_host: str
    lavalink_port: int
    lavalink_password: str
    command_prefix: str = "."
    owner_id: int = 118882030116274176
    default_music_volume: int = 25
    max_music_volume: int = 75
    currency_name: str = "coins"


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _resolve_discord_token(bot_env: str) -> str:
    """Pick the Discord token for the current environment.

    - local/dev: prefer DISCORD_DEV_TOKEN, fall back to DISCORD_TOKEN
    - production: prefer DISCORD_TOKEN, fall back to DISCORD_DEV_TOKEN
    """
    prod_token = os.getenv("DISCORD_TOKEN", "").strip()
    dev_token = os.getenv("DISCORD_DEV_TOKEN", "").strip()

    if bot_env in {"local", "dev", "development"}:
        token = dev_token or prod_token
        if not token:
            raise RuntimeError(
                "Missing Discord token for local use. Set DISCORD_DEV_TOKEN "
                "(recommended) or DISCORD_TOKEN in .env"
            )
        return token

    token = prod_token or dev_token
    if not token:
        raise RuntimeError(
            "Missing Discord token for production. Set DISCORD_TOKEN in .env"
        )
    return token


def load_settings() -> Settings:
    bot_env = os.getenv("BOT_ENV", "local").strip().lower()
    database_path = Path(os.getenv("DATABASE_PATH", "data/zibot.db"))
    database_path.parent.mkdir(parents=True, exist_ok=True)

    max_music_volume = max(0, min(100, int(os.getenv("MAX_MUSIC_VOLUME", "75"))))
    currency_name = os.getenv("CURRENCY_NAME", "coins").strip() or "coins"

    return Settings(
        discord_token=_resolve_discord_token(bot_env),
        bot_env=bot_env,
        database_path=database_path,
        lavalink_host=os.getenv("LAVALINK_HOST", "127.0.0.1"),
        lavalink_port=int(os.getenv("LAVALINK_PORT", "433")),
        lavalink_password=os.getenv("LAVALINK_PASSWORD", "youshallnotpass"),
        command_prefix=os.getenv("COMMAND_PREFIX", "."),
        owner_id=int(os.getenv("OWNER_ID", "118882030116274176")),
        default_music_volume=max(
            0,
            min(max_music_volume, int(os.getenv("DEFAULT_MUSIC_VOLUME", "25"))),
        ),
        max_music_volume=max_music_volume,
        currency_name=currency_name,
    )


settings = load_settings()
