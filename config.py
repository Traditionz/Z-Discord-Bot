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
    database_path: Path
    profiles_path: Path
    lavalink_host: str
    lavalink_port: int
    lavalink_password: str
    command_prefix: str = "."
    owner_id: int = 118882030116274176
    default_music_volume: int = 50
    max_music_volume: int = 50


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def load_settings() -> Settings:
    database_path = Path(os.getenv("DATABASE_PATH", "data/zibot.db"))
    database_path.parent.mkdir(parents=True, exist_ok=True)

    max_music_volume = max(0, min(100, int(os.getenv("MAX_MUSIC_VOLUME", "50"))))

    return Settings(
        discord_token=_require_env("DISCORD_TOKEN"),
        database_path=database_path,
        profiles_path=Path(os.getenv("PROFILES_PATH", "profiles.json")),
        lavalink_host=os.getenv("LAVALINK_HOST", "127.0.0.1"),
        lavalink_port=int(os.getenv("LAVALINK_PORT", "433")),
        lavalink_password=os.getenv("LAVALINK_PASSWORD", "youshallnotpass"),
        command_prefix=os.getenv("COMMAND_PREFIX", "."),
        owner_id=int(os.getenv("OWNER_ID", "118882030116274176")),
        default_music_volume=max(
            0,
            min(max_music_volume, int(os.getenv("DEFAULT_MUSIC_VOLUME", "50"))),
        ),
        max_music_volume=max_music_volume,
    )


settings = load_settings()
