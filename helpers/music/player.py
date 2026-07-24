from __future__ import annotations

import discord
import wavelink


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
        self.home: discord.TextChannel | None = None
        self.controller_message: discord.Message | None = None
        self.autoplay = wavelink.AutoPlayMode.disabled

    async def reset_audio_filters(self) -> None:
        """Clear Lavalink filters (EQ, bass boost, etc.) if any were applied."""
        await self.set_filters(None)

    async def enqueue(
        self,
        item: wavelink.Playable | wavelink.Playlist | list[wavelink.Playable],
    ) -> int:
        return await self.queue.put_wait(item)

    async def play_next(self, *, volume: int | None = None) -> wavelink.Playable | None:
        if self.queue.is_empty:
            return None
        track = self.queue.get()
        await self.play(track, volume=volume)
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
        """Skip the current track and play the next queued track."""
        await self.skip(force=True)
        if self.queue.is_empty:
            return None
        return await self.play_next(volume=volume)
