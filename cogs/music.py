from __future__ import annotations

import logging
from typing import cast

import discord
import wavelink
from discord.ext import commands

from helpers.music.embeds import build_now_playing_embed, build_queue_embed
from helpers.music.player import MusicPlayer
from config import settings
from helpers.music.utils import (
    get_music_player,
    tag_tracks,
    user_volume,
    wavelink_volume,
)
from helpers.music.views import MusicControlView, QueuePaginator

logger = logging.getLogger(__name__)


class Music(commands.Cog):
    """Lavalink-powered music playback with an interactive control panel."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def seek_relative(self, player: MusicPlayer, seconds: int) -> None:
        if not player.current:
            return
        if not player.current.is_seekable:
            return
        length = player.current.length or 0
        target = max(0, min(length, (player.position or 0) + (seconds * 1000)))
        await player.seek(target)

    async def _resolve_query(self, ctx: commands.Context, query: str) -> wavelink.Search | None:
        tracks = await wavelink.Playable.search(query)
        if not tracks:
            await ctx.send(f"🔍 No results found for `{query}`.")
            return None
        return tag_tracks(tracks, ctx.author)

    async def _ensure_controller(self, player: MusicPlayer) -> None:
        if not player.home:
            return

        embed = build_now_playing_embed(player)
        view = MusicControlView(player, self)

        if player.controller_message:
            try:
                await player.controller_message.edit(embed=embed, view=view)
                return
            except discord.HTTPException:
                player.controller_message = None

        player.controller_message = await player.home.send(embed=embed, view=view)

    async def _enqueue_and_maybe_play(
        self,
        ctx: commands.Context,
        player: MusicPlayer,
        tracks: wavelink.Search,
        *,
        announce: bool = True,
    ) -> int:
        if isinstance(tracks, wavelink.Playlist):
            added = await player.enqueue(tracks)
            if announce:
                await ctx.send(f"📥 Added playlist **{tracks.name}** ({added} tracks).")
            return added

        track = tracks[0]
        await player.enqueue(track)
        if announce:
            await ctx.send(f"📥 Added **{track.title}** to the queue.")
        return 1

    async def _ensure_playback(self, player: MusicPlayer) -> None:
        """Start playback when idle but tracks remain in the queue."""
        if player.playing and player.current:
            return

        if player.queue.is_empty:
            await self._ensure_controller(player)
            return

        await player.play_next(volume=wavelink_volume(settings.default_music_volume))

    @commands.Cog.listener()
    async def on_wavelink_track_end(self, payload: wavelink.TrackEndEventPayload) -> None:
        """Advance the queue when a track finishes naturally."""
        player = cast(MusicPlayer | None, payload.player)
        if not player or not player.connected:
            return

        if payload.reason == "cleanup":
            return

        if payload.reason not in ("finished", "loadFailed"):
            await self._ensure_controller(player)
            return

        await self._ensure_playback(player)

    @commands.Cog.listener()
    async def on_wavelink_track_exception(self, payload: wavelink.TrackExceptionEventPayload) -> None:
        """Surface Lavalink playback failures with actionable guidance."""
        player = cast(MusicPlayer | None, payload.player)
        if not player or not player.home:
            return

        exc = payload.exception
        if exc is None:
            message = "Unknown playback error"
        else:
            message = str(
                getattr(exc, "message", None)
                or getattr(exc, "cause", None)
                or exc
            )
        # Discord messages are capped at 2000 chars; stack traces must be truncated.
        short = message.replace("\n", " ")[:280]
        logger.error("Track exception: %s", message[:2000])

        lower = message.lower()
        if "action functions from script" in lower or "problematic youtube player script" in lower or "must find sig function" in lower:
            await player.home.send(
                "❌ **Playback failed** — outdated YouTube cipher.\n"
                "Ensure `remoteCipher` is set in `application.yml`, recreate Lavalink, "
                "and clear old plugin jars if needed."
            )
        elif (
            "requires login" in lower
            or "not a bot" in lower
            or "all clients failed" in lower
        ):
            await player.home.send(
                "❌ **YouTube blocked this server IP.**\n"
                "Ensure `TV` is in `application.yml` clients, OAuth is enabled, and "
                "`YOUTUBE_OAUTH_REFRESH_TOKEN` is set in `.env`, then:\n"
                "`docker compose up -d --force-recreate lavalink`"
            )
        else:
            await player.home.send(f"❌ **Playback failed:** `{short}`")

    @commands.Cog.listener()
    async def on_wavelink_track_start(self, payload: wavelink.TrackStartEventPayload) -> None:
        player = cast(MusicPlayer | None, payload.player)
        if not player:
            return
        await self._ensure_controller(player)

    @commands.Cog.listener()
    async def on_wavelink_inactive_player(self, player: wavelink.Player) -> None:
        music_player = cast(MusicPlayer, player)
        await music_player.full_stop()
        if music_player.home and music_player.controller_message:
            try:
                embed = build_now_playing_embed(music_player)
                embed.description = "👋 Left the voice channel due to inactivity."
                await music_player.controller_message.edit(embed=embed, view=None)
            except discord.HTTPException:
                pass

    @commands.command(name="play", aliases=["p"])
    @commands.guild_only()
    async def play(self, ctx: commands.Context, *, query: str) -> None:
        """Play a song or playlist from a search query or URL."""
        player = await get_music_player(ctx)
        if not player:
            return

        tracks = await self._resolve_query(ctx, query)
        if not tracks:
            return

        await self._enqueue_and_maybe_play(ctx, player, tracks)
        await self._ensure_playback(player)

    @commands.command(name="add_track", aliases=["add", "enqueue"])
    @commands.guild_only()
    async def add_track(self, ctx: commands.Context, *, query: str) -> None:
        """Add a track or playlist to the queue without interrupting playback."""
        player = await get_music_player(ctx)
        if not player:
            return

        tracks = await self._resolve_query(ctx, query)
        if not tracks:
            return

        await self._enqueue_and_maybe_play(ctx, player, tracks)
        await self._ensure_playback(player)

    @commands.command(name="skip", aliases=["s", "next", "skipto"])
    @commands.guild_only()
    async def skip(self, ctx: commands.Context, position: int | None = None) -> None:
        """Skip the current track, or jump to a queued track by number (e.g. `.skip 3`)."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 Nothing is playing.")
            return

        if not player.playing and player.queue.is_empty:
            await ctx.send("📭 Nothing to skip.")
            return

        if position is None:
            await player.skip_and_advance(volume=wavelink_volume(settings.default_music_volume))
            await ctx.message.add_reaction("⏭️")
            await self._ensure_controller(player)
            return

        try:
            await player.skip_to(position)
        except ValueError as exc:
            await ctx.send(f"⚠️ {exc}")
            return

        await ctx.send(f"⏭️ Skipped to track **#{position}** in the queue.")
        await self._ensure_controller(player)

    @commands.command(name="clear", aliases=["clearqueue", "cq"])
    @commands.guild_only()
    async def clear_queue(self, ctx: commands.Context) -> None:
        """Clear upcoming tracks from the queue (keeps the current song)."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 No active music session.")
            return

        removed = player.clear_upcoming()
        if removed == 0:
            await ctx.send("📭 Queue is already empty.")
            return

        await ctx.send(f"🗑️ Cleared **{removed}** track(s) from the queue.")
        await self._ensure_controller(player)

    @commands.command(name="pause", aliases=["resume", "toggle"])
    @commands.guild_only()
    async def pause(self, ctx: commands.Context) -> None:
        """Pause or resume playback."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        await player.pause(not player.paused)
        emoji = "▶️" if player.paused else "⏸️"
        await ctx.message.add_reaction(emoji)
        await self._ensure_controller(player)

    @commands.command(name="stop")
    @commands.guild_only()
    async def stop(self, ctx: commands.Context) -> None:
        """Stop playback, clear the queue, and disconnect."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 Nothing is playing.")
            return

        await player.full_stop()
        if player.controller_message:
            try:
                embed = build_now_playing_embed(player)
                embed.description = "⏹️ Playback stopped and queue cleared."
                await player.controller_message.edit(embed=embed, view=None)
            except discord.HTTPException:
                pass
        await ctx.message.add_reaction("⏹️")

    @commands.command(name="set_volume", aliases=["volume", "vol"])
    @commands.guild_only()
    async def set_volume(self, ctx: commands.Context, percent: int) -> None:
        """Set player volume from 0 to 50."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 Join voice and start playback first.")
            return

        if percent < 0 or percent > settings.max_music_volume:
            await ctx.send(f"🔊 Volume must be between **0** and **{settings.max_music_volume}**.")
            return

        clamped = min(percent, settings.max_music_volume)
        await player.set_volume(wavelink_volume(clamped))
        await ctx.send(f"🔊 Volume set to **{clamped}%**.")
        await self._ensure_controller(player)

    @commands.command(name="fastforward", aliases=["ff", "forward"])
    @commands.guild_only()
    async def fastforward(self, ctx: commands.Context, seconds: int = 10) -> None:
        """Fast-forward the current track by x seconds."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        if seconds <= 0:
            await ctx.send("⏩ Seconds must be greater than zero.")
            return

        if not player.current.is_seekable:
            await ctx.send("⏩ This track cannot be seeked.")
            return

        await self.seek_relative(player, seconds)
        await ctx.send(f"⏩ Fast-forwarded **{seconds}s**.")
        await self._ensure_controller(player)

    @commands.command(name="rewind", aliases=["rw", "back"])
    @commands.guild_only()
    async def rewind(self, ctx: commands.Context, seconds: int = 10) -> None:
        """Rewind the current track by x seconds."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        if seconds <= 0:
            await ctx.send("⏪ Seconds must be greater than zero.")
            return

        if not player.current.is_seekable:
            await ctx.send("⏪ This track cannot be seeked.")
            return

        await self.seek_relative(player, -seconds)
        await ctx.send(f"⏪ Rewound **{seconds}s**.")
        await self._ensure_controller(player)

    @commands.command(name="queue", aliases=["q"])
    @commands.guild_only()
    async def queue(self, ctx: commands.Context) -> None:
        """Show the current track and upcoming queue."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("📭 No active music session.")
            return

        embed = build_queue_embed(player)
        view = QueuePaginator(player) if len(player.queue) > 10 else None
        await ctx.send(embed=embed, view=view)

    @commands.command(name="nowplaying", aliases=["np"])
    @commands.guild_only()
    async def nowplaying(self, ctx: commands.Context) -> None:
        """Show the currently playing track."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        await ctx.send(embed=build_now_playing_embed(player))

    @commands.command(name="shuffle")
    @commands.guild_only()
    async def shuffle(self, ctx: commands.Context) -> None:
        """Shuffle the remaining queue."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or player.queue.is_empty:
            await ctx.send("📭 Queue is empty.")
            return

        player.queue.shuffle()
        await ctx.send("🔀 Queue shuffled.")
        await self._ensure_controller(player)

    @commands.command(name="loop")
    @commands.guild_only()
    async def loop(self, ctx: commands.Context, mode: str | None = None) -> None:
        """Set loop mode: off, track, or queue."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 Nothing is playing.")
            return

        mapping = {
            "off": wavelink.QueueMode.normal,
            "none": wavelink.QueueMode.normal,
            "normal": wavelink.QueueMode.normal,
            "track": wavelink.QueueMode.loop,
            "song": wavelink.QueueMode.loop,
            "queue": wavelink.QueueMode.loop_all,
            "all": wavelink.QueueMode.loop_all,
        }

        if mode is None:
            cycle = {
                wavelink.QueueMode.normal: wavelink.QueueMode.loop,
                wavelink.QueueMode.loop: wavelink.QueueMode.loop_all,
                wavelink.QueueMode.loop_all: wavelink.QueueMode.normal,
            }
            player.queue.mode = cycle[player.queue.mode]
        else:
            selected = mapping.get(mode.lower())
            if selected is None:
                await ctx.send("🔁 Use `off`, `track`, or `queue`.")
                return
            player.queue.mode = selected

        await ctx.send(f"🔁 Loop mode set to **{player.queue.mode.name}**.")
        await self._ensure_controller(player)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Music(bot))
