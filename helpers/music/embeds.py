from __future__ import annotations

import discord
import wavelink

from helpers.embeds import Colors
from helpers.music.utils import format_duration, loop_mode_label, progress_bar, track_requester, user_volume


def build_now_playing_embed(player: wavelink.Player) -> discord.Embed:
    track = player.current
    embed = discord.Embed(
        title="🎶 Now Playing",
        colour=Colors.DEFAULT,
    )

    if not track:
        embed.description = "*Nothing is playing right now.*"
        embed.add_field(name="Volume", value=f"{user_volume(player.volume)}%", inline=True)
        embed.add_field(name="Loop", value=loop_mode_label(player.queue.mode), inline=True)
        embed.add_field(name="Up Next", value=f"{len(player.queue)} track(s)", inline=True)
        return embed

    position = player.position or 0
    length = track.length or 0
    status = "⏸️ Paused" if player.paused else "▶️ Playing"

    embed.description = (
        f"**[{track.title}]({track.uri})**\n"
        f"`{track.author or 'Unknown artist'}`\n\n"
        f"{progress_bar(position, length)}\n"
        f"`{format_duration(position)} / {format_duration(length)}`"
    )
    embed.add_field(name="Status", value=status, inline=True)
    embed.add_field(name="Volume", value=f"{user_volume(player.volume)}%", inline=True)
    embed.add_field(name="Loop", value=loop_mode_label(player.queue.mode), inline=True)
    embed.add_field(name="Requested by", value=track_requester(track), inline=True)
    embed.add_field(name="Source", value=str(track.source or "unknown").title(), inline=True)
    embed.add_field(name="Queue", value=f"{len(player.queue)} remaining", inline=True)

    if track.artwork:
        embed.set_thumbnail(url=track.artwork)

    return embed


def build_queue_embed(player: wavelink.Player, *, page: int = 0, per_page: int = 10) -> discord.Embed:
    embed = discord.Embed(
        title="📜 Music Queue",
        colour=Colors.INFO,
    )

    if player.current:
        current = player.current
        embed.add_field(
            name="▶️ Now Playing",
            value=(
                f"**[{current.title}]({current.uri})**\n"
                f"`{format_duration(player.position)} / {format_duration(current.length)}` • "
                f"{track_requester(current)}"
            ),
            inline=False,
        )
    else:
        embed.add_field(name="▶️ Now Playing", value="*Nothing playing*", inline=False)

    queue_items = list(player.queue)
    if not queue_items:
        embed.add_field(name="Up Next", value="*Queue is empty*", inline=False)
        return embed

    start = page * per_page
    end = start + per_page
    lines: list[str] = []
    for index, track in enumerate(queue_items[start:end], start=start + 1):
        duration = format_duration(track.length)
        lines.append(f"`{index:02d}.` **[{track.title}]({track.uri})** `{duration}` • {track_requester(track)}")

    total_pages = max(1, (len(queue_items) + per_page - 1) // per_page)
    embed.add_field(
        name=f"Up Next ({len(queue_items)} track{'s' if len(queue_items) != 1 else ''})",
        value="\n".join(lines),
        inline=False,
    )
    embed.set_footer(text=f"Page {page + 1}/{total_pages}")
    return embed
