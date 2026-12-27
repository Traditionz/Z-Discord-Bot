from __future__ import annotations

from datetime import datetime, timezone

import discord
import wavelink

from helpers.embeds import Colors, EmbedBuilder
from helpers.music.utils import (
    format_duration,
    format_progress_bar,
    loop_mode_label,
    track_display,
    track_requester,
    user_volume,
)

CONTROLLER_EMBED_TITLE = "🎶 Now Playing"


def build_now_playing_embed(player: wavelink.Player) -> discord.Embed:
    track = player.current

    if not track:
        return (
            EmbedBuilder(
                title=CONTROLLER_EMBED_TITLE,
                description="*Nothing is playing right now.*",
                color=Colors.DEFAULT,
            )
            .add_field("Volume", f"{user_volume(player.volume)}%")
            .add_field("Loop", loop_mode_label(player.queue.mode))
            .add_field("Up Next", f"{len(player.queue)} track(s)")
            .set_footer("Queue a song with .play • Music controller")
            .set_timestamp(datetime.now(timezone.utc))
            .build()
        )

    length = int(track.length or 0)
    position = int(player.position or 0)
    status = "⏸️ Paused" if player.paused else "▶️ Playing"
    progress = format_progress_bar(position, length)
    description = f"{track_display(track)}\n*{track.author or 'Unknown artist'}*"
    if progress:
        description += f"\n\n{progress}  `{format_duration(position)} / {format_duration(length)}`"

    builder = (
        EmbedBuilder(
            title=CONTROLLER_EMBED_TITLE,
            description=description,
            color=Colors.DEFAULT,
        )
        .add_field("Status", status)
        .add_field("Volume", f"{user_volume(player.volume)}%")
        .add_field("Loop", loop_mode_label(player.queue.mode))
        .add_field("Requested by", track_requester(track))
        .add_field("Queue", f"{len(player.queue)} remaining")
    )
    # Third field on the last row: Duration for live/streams, spacer once pos/total is in description.
    if progress:
        builder.add_field("\u200b", "\u200b")
    else:
        builder.add_field("Duration", format_duration(length) if length > 0 else "Live")

    builder.set_footer("Use .time for remaining playback • Music controller")
    builder.set_timestamp(datetime.now(timezone.utc))

    if track.artwork:
        builder.set_thumbnail(track.artwork)

    return builder.build()


def build_queue_embed(
    player: wavelink.Player, *, page: int = 0, per_page: int = 10
) -> discord.Embed:
    builder = EmbedBuilder(title="📜 Music Queue", color=Colors.INFO)

    if player.current:
        current = player.current
        builder.add_field(
            "▶️ Now Playing",
            (
                f"{track_display(current)}\n"
                f"`{format_duration(current.length)}` • {track_requester(current)}"
            ),
            inline=False,
        )
    else:
        builder.add_field("▶️ Now Playing", "*Nothing playing*", inline=False)

    queue_items = list(player.queue)
    if not queue_items:
        return builder.add_field("Up Next", "*Queue is empty*", inline=False).build()

    start = page * per_page
    end = start + per_page
    lines: list[str] = []
    for index, track in enumerate(queue_items[start:end], start=start + 1):
        duration = format_duration(track.length)
        lines.append(
            f"`{index:02d}.` {track_display(track)} `{duration}` • {track_requester(track)}"
        )

    total_pages = max(1, (len(queue_items) + per_page - 1) // per_page)
    return (
        builder.add_field(
            f"Up Next ({len(queue_items)} track{'s' if len(queue_items) != 1 else ''})",
            "\n".join(lines),
            inline=False,
        )
        .set_footer(f"Page {page + 1}/{total_pages} • .skip N jumps to a track")
        .build()
    )
