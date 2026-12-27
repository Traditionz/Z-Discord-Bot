"""Reusable embed builder used across cogs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import discord

TITLE_LIMIT = 256
DESCRIPTION_LIMIT = 4096
FIELD_NAME_LIMIT = 256
FIELD_VALUE_LIMIT = 1024
FOOTER_LIMIT = 2048
AUTHOR_LIMIT = 256


def clip(text: str | None, limit: int) -> str | None:
    """Trim ``text`` to Discord's field limits, appending an ellipsis when needed."""
    if text is None:
        return None
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit == 1:
        return text[:1]
    return text[: limit - 1] + "…"


class Colors:
    """Shared palette for consistent bot branding."""

    DEFAULT = discord.Color.blurple()
    SUCCESS = discord.Color.green()
    ERROR = discord.Color.red()
    WARNING = discord.Color.orange()
    INFO = discord.Color.blue()
    GOLD = discord.Color.gold()
    PROFILE = discord.Color.from_rgb(255, 192, 203)
    EXAMPLE = discord.Color.from_rgb(152, 251, 152)


class EmbedBuilder:
    """Fluent wrapper around discord.Embed construction."""

    def __init__(
        self,
        *,
        title: str | None = None,
        description: str | None = None,
        color: discord.Color | int = Colors.DEFAULT,
    ) -> None:
        self._title = title
        self._description = description
        self._color = color
        self._author: dict[str, Any] | None = None
        self._footer: dict[str, Any] | None = None
        self._thumbnail: str | None = None
        self._image: str | None = None
        self._fields: list[tuple[str, str, bool]] = []
        self._timestamp: datetime | None = None

    def set_title(self, title: str) -> EmbedBuilder:
        self._title = title
        return self

    def set_description(self, description: str) -> EmbedBuilder:
        self._description = description
        return self

    def set_color(self, color: discord.Color | int) -> EmbedBuilder:
        self._color = color
        return self

    def set_timestamp(self, timestamp: datetime | None) -> EmbedBuilder:
        self._timestamp = timestamp
        return self

    def set_author(
        self,
        name: str,
        *,
        url: str | None = None,
        icon_url: str | None = None,
    ) -> EmbedBuilder:
        self._author = {"name": name, "url": url, "icon_url": icon_url}
        return self

    def set_footer(self, text: str, *, icon_url: str | None = None) -> EmbedBuilder:
        self._footer = {"text": text, "icon_url": icon_url}
        return self

    def set_thumbnail(self, url: str) -> EmbedBuilder:
        self._thumbnail = url
        return self

    def set_image(self, url: str) -> EmbedBuilder:
        self._image = url
        return self

    def add_field(self, name: str, value: str, inline: bool = True) -> EmbedBuilder:
        self._fields.append((name, value, inline))
        return self

    def build(self) -> discord.Embed:
        embed = discord.Embed(
            title=clip(self._title, TITLE_LIMIT),
            description=clip(self._description, DESCRIPTION_LIMIT),
            colour=self._color,
            timestamp=self._timestamp,
        )

        if self._author:
            author = {k: v for k, v in self._author.items() if v is not None}
            if "name" in author:
                author["name"] = clip(str(author["name"]), AUTHOR_LIMIT)
            embed.set_author(**author)

        if self._footer:
            footer = {k: v for k, v in self._footer.items() if v is not None}
            if "text" in footer:
                footer["text"] = clip(str(footer["text"]), FOOTER_LIMIT)
            embed.set_footer(**footer)

        if self._thumbnail:
            embed.set_thumbnail(url=self._thumbnail)

        if self._image:
            embed.set_image(url=self._image)

        for name, value, inline in self._fields:
            embed.add_field(
                name=clip(name, FIELD_NAME_LIMIT) or "\u200b",
                value=clip(value, FIELD_VALUE_LIMIT) or "\u200b",
                inline=inline,
            )

        return embed
