from __future__ import annotations

import pytest

from config import load_settings


def test_local_prefers_dev_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("DISCORD_TOKEN", "prod-token")
    settings = load_settings()
    assert settings.discord_token == "dev-token"
    assert settings.bot_env == "local"


def test_production_prefers_prod_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "production")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("DISCORD_TOKEN", "prod-token")
    settings = load_settings()
    assert settings.discord_token == "prod-token"


def test_missing_token_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "production")
    monkeypatch.delenv("DISCORD_TOKEN", raising=False)
    monkeypatch.delenv("DISCORD_DEV_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="Missing Discord token"):
        load_settings()


def test_owner_id_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.delenv("OWNER_ID", raising=False)
    settings = load_settings()
    assert settings.owner_id is None


def test_owner_id_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("OWNER_ID", "42")
    settings = load_settings()
    assert settings.owner_id == 42


def test_invalid_port_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("LAVALINK_PORT", "not-a-number")
    with pytest.raises(RuntimeError, match="LAVALINK_PORT"):
        load_settings()


def test_volume_clamped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("MAX_MUSIC_VOLUME", "200")
    monkeypatch.setenv("DEFAULT_MUSIC_VOLUME", "90")
    settings = load_settings()
    assert settings.max_music_volume == 100
    assert settings.default_music_volume == 90


def test_default_volume_cannot_exceed_max(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_ENV", "local")
    monkeypatch.setenv("DISCORD_DEV_TOKEN", "dev-token")
    monkeypatch.setenv("MAX_MUSIC_VOLUME", "40")
    monkeypatch.setenv("DEFAULT_MUSIC_VOLUME", "80")
    settings = load_settings()
    assert settings.max_music_volume == 40
    assert settings.default_music_volume == 40
