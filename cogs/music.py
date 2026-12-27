from __future__ import annotations

import logging
from typing import cast

import discord
import wavelink
from discord.ext import commands

from config import settings
from helpers.discord_utils import safe_react
from helpers.music.embeds import CONTROLLER_EMBED_TITLE, build_now_playing_embed, build_queue_embed
from helpers.music.player import MusicPlayer
from helpers.music.utils import (
    format_duration,
    get_music_player,
    loop_mode_label,
    tag_tracks,
    track_end_action,
    wavelink_volume,
)
from helpers.music.views import MusicControlView, QueuePaginator

logger = logging.getLogger(__name__)


class Music(commands.Cog):
    """Lavalink-powered music playback with an interactive control panel."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # guild_id -> home channel for cleanup if voice_client is already gone
        self._home_channels: dict[int, discord.abc.Messageable] = {}

    async def seek_relative(self, player: MusicPlayer, seconds: int) -> None:
        if not player.current:
            return
        if not player.current.is_seekable:
            return
        length = player.current.length or 0
        target = max(0, min(length, (player.position or 0) + (seconds * 1000)))
        await player.seek(target)

    async def _resolve_query(self, ctx: commands.Context, query: str) -> wavelink.Search | None:
        query = query.strip()
        if not query:
            await ctx.send("🔍 Provide a search query or URL.")
            return None
        if len(query) > 200:
            query = query[:200]

        try:
            tracks = await wavelink.Playable.search(query)
        except Exception:
            logger.exception("Track search failed for %r", query)
            await ctx.send("❌ Search failed. Check that Lavalink is running and try again.")
            return None

        if not tracks:
            safe_query = query.replace("`", "'")
            await ctx.send(f"🔍 No results found for `{safe_query}`.")
            return None
        return tag_tracks(tracks, ctx.author)

    def _is_controller_message(self, message: discord.Message) -> bool:
        if not self.bot.user or message.author.id != self.bot.user.id:
            return False
        if not message.embeds:
            return False
        return message.embeds[0].title == CONTROLLER_EMBED_TITLE

    async def _cleanup_stale_controllers(
        self,
        channel: discord.abc.Messageable,
        keep: discord.Message | None,
    ) -> None:
        """Delete duplicate controller embeds in recent channel history."""
        if not isinstance(channel, discord.TextChannel | discord.Thread | discord.VoiceChannel):
            return

        try:
            async for message in channel.history(limit=40):
                if keep is not None and message.id == keep.id:
                    continue
                if not self._is_controller_message(message):
                    continue
                try:
                    await message.delete()
                except discord.HTTPException:
                    pass
        except discord.HTTPException:
            logger.debug("Could not scan channel history for stale controllers", exc_info=True)

    async def _delete_controller(self, player: MusicPlayer) -> None:
        """Remove the active controller and any duplicates."""
        home = player.home
        if player.guild:
            self._home_channels.pop(player.guild.id, None)

        if player.controller_message:
            try:
                await player.controller_message.delete()
            except discord.HTTPException:
                pass
            player.controller_message = None

        if home:
            await self._cleanup_stale_controllers(home, None)

    async def _ensure_controller(self, player: MusicPlayer) -> None:
        """Keep exactly one controller embed in the home channel.

        Strategy:
        1. Prefer editing the known controller message (preserves message identity).
        2. If missing/uneditable, send a new one, then delete older duplicates.
        Button emoji state is rebuilt from the live player (does not carry across messages).
        """
        if not player.home:
            return

        if player.guild:
            self._home_channels[player.guild.id] = player.home

        embed = build_now_playing_embed(player)
        view = MusicControlView(player, self)

        if player.controller_message:
            try:
                await player.controller_message.edit(embed=embed, view=view)
                await self._cleanup_stale_controllers(player.home, player.controller_message)
                return
            except discord.HTTPException:
                player.controller_message = None

        # Create first so the live view is never gap-less, then prune duplicates.
        try:
            new_message = await player.home.send(embed=embed, view=view)
        except discord.HTTPException:
            logger.exception("Failed to send music controller")
            return
        await self._cleanup_stale_controllers(player.home, new_message)
        player.controller_message = new_message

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
        """Start playback when idle but tracks remain; remove controller when done."""
        if player.playing and player.current:
            await self._ensure_controller(player)
            return

        if player.queue.is_empty:
            await self._delete_controller(player)
            return

        await player.play_next()

    @commands.Cog.listener()
    async def on_wavelink_track_end(self, payload: wavelink.TrackEndEventPayload) -> None:
        """Advance the queue when a track finishes naturally.

        Skip/stop already call ``play_next`` themselves. Auto-advancing on
        ``stopped``/``replaced`` races those calls and can skip extra tracks.
        """
        player = cast(MusicPlayer | None, payload.player)
        if not player:
            return

        action = track_end_action(
            payload.reason,
            connected=bool(player.connected),
            queue_empty=player.queue.is_empty,
            playing=bool(player.playing),
        )
        if action == "delete":
            await self._delete_controller(player)
            return
        if action == "ignore":
            return
        await self._ensure_playback(player)

    @commands.Cog.listener()
    async def on_wavelink_track_exception(
        self, payload: wavelink.TrackExceptionEventPayload
    ) -> None:
        """Surface Lavalink playback failures with actionable guidance."""
        player = cast(MusicPlayer | None, payload.player)
        if not player or not player.home:
            return

        exc = payload.exception
        if exc is None:
            message = "Unknown playback error"
        else:
            message = str(getattr(exc, "message", None) or getattr(exc, "cause", None) or exc)
        short = message.replace("\n", " ")[:280]
        logger.error("Track exception: %s", message[:2000])

        lower = message.lower()
        try:
            if (
                "action functions from script" in lower
                or "problematic youtube player script" in lower
                or "must find sig function" in lower
            ):
                await player.home.send(
                    "❌ **Playback failed** — outdated YouTube cipher.\n"
                    "Ensure `remoteCipher` is set in `application.yml`, recreate Lavalink, "
                    "and clear old plugin jars if needed."
                )
            elif "requires login" in lower or "not a bot" in lower or "all clients failed" in lower:
                await player.home.send(
                    "❌ **YouTube blocked this server IP.**\nEnsure OAuth is enabled."
                )
            else:
                await player.home.send(f"❌ **Playback failed:** `{short}`")
        except discord.HTTPException:
            logger.debug("Could not send track exception notice", exc_info=True)

    @commands.Cog.listener()
    async def on_wavelink_track_stuck(self, payload: wavelink.TrackStuckEventPayload) -> None:
        player = cast(MusicPlayer | None, payload.player)
        if not player:
            return
        logger.warning("Track stuck for %sms on %s", payload.threshold, payload.track.title)
        next_track = await player.skip_current()
        await self._after_skip(player, next_track)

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
        await self._delete_controller(music_player)

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        """Delete the controller when the bot leaves a voice channel."""
        if not self.bot.user or member.id != self.bot.user.id:
            return
        if before.channel is None or after.channel is not None:
            return

        player = cast(MusicPlayer | None, member.guild.voice_client)
        if player:
            await self._delete_controller(player)
            return

        home = self._home_channels.pop(member.guild.id, None)
        if home:
            await self._cleanup_stale_controllers(home, None)

    @commands.command(name="play", aliases=["p"])
    @commands.guild_only()
    @commands.cooldown(1, 1, commands.BucketType.user)
    async def play(self, ctx: commands.Context, *, query: str) -> None:
        """Play a song or playlist from a search query or URL."""
        player = await get_music_player(ctx)
        if not player:
            return

        tracks = await self._resolve_query(ctx, query)
        if not tracks:
            return

        await self._enqueue_and_maybe_play(ctx, player, tracks)
        await self._ensure_controller(player)
        await self._ensure_playback(player)

    @commands.command(name="add_track", aliases=["add", "enqueue"])
    @commands.guild_only()
    @commands.cooldown(1, 1, commands.BucketType.user)
    async def add_track(self, ctx: commands.Context, *, query: str) -> None:
        """Add a track or playlist to the queue without interrupting playback."""
        player = await get_music_player(ctx)
        if not player:
            return

        tracks = await self._resolve_query(ctx, query)
        if not tracks:
            return

        await self._enqueue_and_maybe_play(ctx, player, tracks)
        await self._ensure_controller(player)
        await self._ensure_playback(player)

    async def _after_skip(self, player: MusicPlayer, next_track: wavelink.Playable | None) -> None:
        """Refresh or remove the controller after a skip."""
        if next_track is not None:
            await self._ensure_controller(player)
        elif player.queue.is_empty:
            # Last track: wavelink may still report current until TrackEndEvent arrives.
            await self._delete_controller(player)
        else:
            await self._ensure_controller(player)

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
            next_track = await player.skip_current()
            await safe_react(ctx.message, "⏭️")
            await self._after_skip(player, next_track)
            return

        try:
            next_track = await player.skip_to(position)
        except ValueError as exc:
            await ctx.send(f"⚠️ {exc}")
            return

        await ctx.send(f"⏭️ Skipped to track **#{position}** in the queue.")
        await self._after_skip(player, next_track)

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
        await safe_react(ctx.message, "⏸️" if player.paused else "▶️")
        await self._ensure_controller(player)

    @commands.command(name="stop")
    @commands.guild_only()
    async def stop(self, ctx: commands.Context) -> None:
        """Stop playback, clear the queue, and disconnect."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player:
            await ctx.send("🎵 Nothing is playing.")
            return

        await self._delete_controller(player)
        await player.full_stop()
        await safe_react(ctx.message, "⏹️")

    @commands.command(name="set_volume", aliases=["volume", "vol"])
    @commands.guild_only()
    async def set_volume(self, ctx: commands.Context, percent: int) -> None:
        """Set player volume from 0 to the configured maximum."""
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
        if len(player.queue) > 10:
            await ctx.send(embed=embed, view=QueuePaginator(player))
        else:
            await ctx.send(embed=embed)

    @commands.command(name="nowplaying", aliases=["np"])
    @commands.guild_only()
    async def nowplaying(self, ctx: commands.Context) -> None:
        """Refresh the music controller embed (does not spam a second panel)."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        player.home = ctx.channel
        await self._ensure_controller(player)
        await safe_react(ctx.message, "🎶")

    @commands.command(name="time", aliases=["remaining", "left", "t"])
    @commands.guild_only()
    async def time_left(self, ctx: commands.Context) -> None:
        """Show elapsed / total / remaining time for the current track."""
        player = cast(MusicPlayer | None, ctx.voice_client)
        if not player or not player.current:
            await ctx.send("🎵 Nothing is playing.")
            return

        position = int(player.position or 0)
        length = int(player.current.length or 0)
        if length <= 0:
            await ctx.send("⏱️ This track has no fixed duration (live/stream).")
            return

        remaining = max(0, length - position)
        status = "paused" if player.paused else "playing"
        await ctx.send(
            f"⏱️ `{format_duration(position)} / {format_duration(length)}` "
            f"— **{format_duration(remaining)}** left ({status})"
        )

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
            player.queue.mode = cycle.get(player.queue.mode, wavelink.QueueMode.loop)
        else:
            selected = mapping.get(mode.lower())
            if selected is None:
                await ctx.send("🔁 Use `off`, `track`, or `queue`.")
                return
            player.queue.mode = selected

        await ctx.send(f"🔁 Loop mode set to **{loop_mode_label(player.queue.mode)}**.")
        await self._ensure_controller(player)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Music(bot))
