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
