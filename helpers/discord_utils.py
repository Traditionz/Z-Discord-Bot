"""Small Discord helpers shared across cogs."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import discord

logger = logging.getLogger(__name__)

_UNSAFE_FILENAME = re.compile(r"[^\w.\-]+", re.UNICODE)


async def safe_react(message: discord.Message, emoji: str) -> None:
    """Add a reaction, ignoring missing permissions or unknown emoji."""
    try:
        await message.add_reaction(emoji)
    except discord.HTTPException:
        logger.debug("Could not add reaction %s on message %s", emoji, message.id, exc_info=True)


def safe_filename(name: str, *, fallback: str = "file") -> str:
    """Strip path separators and odd characters from a file or folder name."""
    cleaned = _UNSAFE_FILENAME.sub("_", Path(name).name).strip("._")
    return (cleaned or fallback)[:80]


def channel_folder_name(channel: discord.abc.Messageable) -> str:
    name = getattr(channel, "name", None)
    if name:
        return safe_filename(str(name), fallback="channel")
    channel_id = getattr(channel, "id", None)
    if channel_id is not None:
        return f"channel_{channel_id}"
    return "channel"
