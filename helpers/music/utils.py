from __future__ import annotations

from typing import TYPE_CHECKING, Literal, cast

import discord
import wavelink
from discord.ext import commands

from config import settings

if TYPE_CHECKING:
    from helpers.music.player import MusicPlayer

TrackEndAction = Literal["advance", "delete", "ignore"]

# Skip/stop issue a stopped/replaced end event and advance the queue themselves.
NATURAL_TRACK_END_REASONS = frozenset({"finished", "loadFailed"})


def format_duration(ms: int | None) -> str:
    if ms is None or ms < 0:
        return "Live"
    total_seconds = ms // 1000
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def format_progress_bar(position_ms: int, length_ms: int, *, width: int = 14) -> str:
    """Build a snapshot progress bar for the current track."""
    if length_ms <= 0 or width <= 0:
        return ""
    ratio = min(1.0, max(0.0, position_ms / length_ms))
    filled = min(width, max(0, round(ratio * width)))
    return "▰" * filled + "▱" * (width - filled)


def user_volume(player_volume: int) -> int:
    """Return the player's Lavalink volume for display (0-1000 scale, normally 0-100).

    Does not clamp down to max — display the real value so a stuck 100 is visible.
    """
    return max(0, int(player_volume))


def clamp_volume_percent(percent: int, *, maximum: int | None = None) -> int:
    """Clamp a user-facing volume percentage to the configured maximum."""
    cap = settings.max_music_volume if maximum is None else maximum
    return max(0, min(cap, int(percent)))


def wavelink_volume(percent: int) -> int:
    """Convert user percentage to Lavalink volume (100 = Discord-normal loudness)."""
    return clamp_volume_percent(percent)


def track_requester(track: wavelink.Playable) -> str:
    extras = track.extras
    if not extras:
        return "Unknown"
    data = dict(extras)
    if data.get("requester_name"):
        return str(data["requester_name"])
    if data.get("requester_id"):
        return f"<@{data['requester_id']}>"
    return "Unknown"


def track_display(track: wavelink.Playable) -> str:
    """Bold title, linked when a URI is present. Brackets are stripped to keep markdown valid."""
    title = (track.title or "Unknown track").replace("[", "(").replace("]", ")")
    if track.uri:
        return f"**[{title}]({track.uri})**"
    return f"**{title}**"


def tag_tracks(tracks: wavelink.Search, requester: discord.abc.User) -> wavelink.Search:
    extras = {
        "requester_id": requester.id,
        "requester_name": requester.display_name,
    }
    if isinstance(tracks, wavelink.Playlist):
        tracks.track_extras(**extras)
    else:
        for track in tracks:
            track.extras = extras
    return tracks


def loop_mode_label(mode: wavelink.QueueMode) -> str:
    if mode is wavelink.QueueMode.loop:
        return "🔂 Loop Track"
    if mode is wavelink.QueueMode.loop_all:
        return "🔁 Loop Queue"
    return "➡️ Normal"


def track_end_action(
    reason: str,
    *,
    connected: bool,
    queue_empty: bool,
    playing: bool,
) -> TrackEndAction:
    """Decide what the music cog should do after a Lavalink TrackEndEvent.

    Skip/stop issue a ``stopped`` (or ``replaced``) end event *and* advance the
    queue themselves. Auto-advancing on those reasons races and can drop tracks.
    """
    if not connected or reason == "cleanup":
        return "delete"
    if reason == "replaced":
        return "ignore"
    if reason == "stopped":
        if queue_empty and not playing:
            return "delete"
        return "ignore"
    if reason in NATURAL_TRACK_END_REASONS:
        return "advance"
    return "advance"


def lavalink_is_ready() -> bool:
    nodes = wavelink.Pool.nodes
    if not nodes:
        return False
    return any(node.status is wavelink.NodeStatus.CONNECTED for node in nodes.values())


async def get_music_player(ctx: commands.Context) -> MusicPlayer | None:
    from helpers.music.player import MusicPlayer

    author = ctx.author
    voice = getattr(author, "voice", None)
    channel = getattr(voice, "channel", None) if voice else None
    if not isinstance(author, discord.Member) or voice is None or channel is None:
        await ctx.send("🎧 Join a voice channel first.")
        return None

    if not lavalink_is_ready():
        await ctx.send("🎵 Music is unavailable right now — Lavalink is not connected.")
        return None

    voice_client = ctx.guild.voice_client if ctx.guild else None
    if voice_client and not isinstance(voice_client, MusicPlayer):
        await ctx.send("⚠️ Another voice session is active. Use `.stop` first.")
        return None

    player = cast(MusicPlayer | None, voice_client)
    if not player:
        try:
            player = await channel.connect(cls=MusicPlayer)
            await player.reset_audio_filters()
            await player.apply_default_volume()
        except (discord.ClientException, discord.Forbidden, discord.HTTPException):
            await ctx.send("❌ I couldn't join your voice channel.")
            return None

    player.home = ctx.channel
    return player
