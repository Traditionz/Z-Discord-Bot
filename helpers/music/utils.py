from __future__ import annotations

from typing import TYPE_CHECKING, cast

import discord
import wavelink
from discord.ext import commands

from config import settings

if TYPE_CHECKING:
    from helpers.music.player import MusicPlayer


def format_duration(ms: int | None) -> str:
    if ms is None or ms < 0:
        return "Live"
    total_seconds = ms // 1000
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def user_volume(player_volume: int) -> int:
    """Return the player's Lavalink volume for display (0-1000 scale, normally 0-100).

    Does not clamp down to max — display the real value so a stuck 100 is visible.
    """
    return max(0, int(player_volume))


def clamp_volume_percent(percent: int) -> int:
    """Clamp a user-facing volume percentage to the configured maximum."""
    return max(0, min(settings.max_music_volume, int(percent)))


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


async def get_music_player(ctx: commands.Context) -> MusicPlayer | None:
    from helpers.music.player import MusicPlayer

    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("🎧 Join a voice channel first.")
        return None

    voice_client = ctx.guild.voice_client if ctx.guild else None
    if voice_client and not isinstance(voice_client, MusicPlayer):
        await ctx.send("⚠️ Another voice session is active. Use `.stop` first.")
        return None

    player = cast(MusicPlayer | None, voice_client)
    if not player:
        try:
            player = await ctx.author.voice.channel.connect(cls=MusicPlayer)
            await player.reset_audio_filters()
            await player.apply_default_volume()
        except discord.ClientException:
            await ctx.send("❌ I couldn't join your voice channel.")
            return None

    player.home = ctx.channel
    return player
