"""Test environment must be set before any project module imports ``config``."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("BOT_ENV", "local")
os.environ.setdefault("DISCORD_DEV_TOKEN", "test-token")
os.environ.setdefault("DISCORD_TOKEN", "test-token")
os.environ.setdefault("DATABASE_PATH", str(Path("/tmp/zibot-pytest.db")))
os.environ.setdefault("COMMAND_PREFIX", ".")
os.environ.setdefault("CURRENCY_NAME", "coins")
