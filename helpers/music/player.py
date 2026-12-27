from __future__ import annotations

import discord
import wavelink

from config import settings
from helpers.music.utils import wavelink_volume


class MusicPlayer(wavelink.Player):
    """Extended Lavalink player with controller UI state."""

    def __init__(
        self,
        client: discord.Client = discord.utils.MISSING,
        channel: discord.abc.Connectable = discord.utils.MISSING,
        *,
        nodes: list[wavelink.Node] | None = None,
    ):
        super().__init__(client, channel, nodes=nodes)
        self.home: discord.abc.Messageable | None = None
        self.controller_message: discord.Message | None = None
        self.autoplay = wavelink.AutoPlayMode.disabled
        # Wavelink defaults every new player to 100; override before first play.
        self._volume = wavelink_volume(settings.default_music_volume)

    async def reset_audio_filters(self) -> None:
        """Clear Lavalink filters (EQ, bass boost, etc.) if any were applied."""
        await self.set_filters(None)

    async def apply_default_volume(self) -> None:
        """Push the configured default volume to Lavalink."""
        await self.set_volume(wavelink_volume(settings.default_music_volume))

    async def enqueue(
        self,
        item: wavelink.Playable | wavelink.Playlist | list[wavelink.Playable],
    ) -> int:
        return await self.queue.put_wait(item)

    async def play_next(self, *, volume: int | None = None) -> wavelink.Playable | None:
        if self.queue.is_empty:
            return None
        track = self.queue.get()
        # Always sync volume explicitly. Wavelink/Lavalink factory default is 100;
        # with MAX_MUSIC_VOLUME < 100 that value can only mean "not configured yet".
        if volume is not None:
            target = wavelink_volume(volume)
        elif self.volume > settings.max_music_volume:
            target = wavelink_volume(settings.default_music_volume)
        else:
            target = wavelink_volume(self.volume)
        await self.set_volume(target)
        await self.play(track)
        return track

    async def full_stop(self) -> None:
        self.queue.clear()
        await self.disconnect()

    def clear_upcoming(self) -> int:
        """Remove all upcoming tracks. Returns how many were cleared."""
        count = len(self.queue)
        if count:
            self.queue.clear()
        return count

    async def skip_to(self, position: int) -> wavelink.Playable | None:
        """Skip the current track and jump to the Nth upcoming track (1-based)."""
        if position < 1:
            raise ValueError("Queue position must be at least 1.")

        queue_size = len(self.queue)
        if position > queue_size:
            raise ValueError(f"Queue only has {queue_size} upcoming track(s).")

        for _ in range(position - 1):
            self.queue.delete(0)

        return await self.skip_and_advance()

    async def skip_and_advance(self, *, volume: int | None = None) -> wavelink.Playable | None:
        """Skip the current track and play the next queued track.

        ``on_wavelink_track_end`` must *not* auto-advance on ``stopped`` /
        ``replaced``, or this races and can drop the next track.
        """
        await self.skip(force=True)
        if self.queue.is_empty:
            return None
        return await self.play_next(volume=volume)

    async def skip_current(self, *, volume: int | None = None) -> wavelink.Playable | None:
        """Skip the current track. Play the next one if the queue has more."""
        if self.queue.is_empty:
            await self.skip(force=True)
            return None
        return await self.skip_and_advance(volume=volume)
