from __future__ import annotations

from typing import TYPE_CHECKING

import discord
import wavelink

from config import settings
from helpers.music.embeds import build_now_playing_embed, build_queue_embed
from helpers.music.utils import clamp_volume_percent, user_volume, wavelink_volume

if TYPE_CHECKING:
    from cogs.music import Music
    from helpers.music.player import MusicPlayer


class MusicControlView(discord.ui.View):
    """Persistent-style control panel with emoji buttons."""

    def __init__(self, player: MusicPlayer, cog: Music):
        super().__init__(timeout=None)
        self.player = player
        self.cog = cog

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not interaction.guild or not interaction.user.voice or not interaction.user.voice.channel:
            await interaction.response.send_message("🎧 Join my voice channel to use these controls.", ephemeral=True)
            return False

        if self.player.channel and interaction.user.voice.channel != self.player.channel:
            await interaction.response.send_message("🔒 You must be in the same voice channel.", ephemeral=True)
            return False

        return True

    async def _refresh_controller(self, interaction: discord.Interaction) -> None:
        embed = build_now_playing_embed(self.player)
        if self.player.controller_message:
            await self.player.controller_message.edit(embed=embed, view=self)
        elif not interaction.response.is_done():
            await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Rewind", emoji="⏪", style=discord.ButtonStyle.secondary, row=0)
    async def rewind_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.cog.seek_relative(self.player, -10)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Pause", emoji="⏯️", style=discord.ButtonStyle.primary, row=0)
    async def pause_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.player.pause(not self.player.paused)
        button.emoji = "▶️" if self.player.paused else "⏸️"
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Skip", emoji="⏭️", style=discord.ButtonStyle.secondary, row=0)
    async def skip_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not self.player.playing and self.player.queue.is_empty:
            await interaction.response.send_message("📭 Nothing to skip.", ephemeral=True)
            return
        await self.player.skip_and_advance(volume=wavelink_volume(settings.default_music_volume))
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Forward", emoji="⏩", style=discord.ButtonStyle.secondary, row=0)
    async def forward_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.cog.seek_relative(self.player, 10)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Stop", emoji="⏹️", style=discord.ButtonStyle.danger, row=0)
    async def stop_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.player.full_stop()
        for item in self.children:
            item.disabled = True
        embed = build_now_playing_embed(self.player)
        embed.description = "⏹️ Playback stopped and queue cleared."
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Vol -", emoji="🔉", style=discord.ButtonStyle.secondary, row=1)
    async def volume_down(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        new_volume = max(0, user_volume(self.player.volume) - 10)
        await self.player.set_volume(wavelink_volume(new_volume))
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Vol +", emoji="🔊", style=discord.ButtonStyle.secondary, row=1)
    async def volume_up(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        new_volume = clamp_volume_percent(user_volume(self.player.volume) + 10)
        await self.player.set_volume(wavelink_volume(new_volume))
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Shuffle", emoji="🔀", style=discord.ButtonStyle.secondary, row=1)
    async def shuffle_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if self.player.queue.is_empty:
            await interaction.response.send_message("📭 Queue is empty.", ephemeral=True)
            return
        self.player.queue.shuffle()
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Loop", emoji="🔁", style=discord.ButtonStyle.secondary, row=1)
    async def loop_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        mode_cycle = {
            wavelink.QueueMode.normal: wavelink.QueueMode.loop,
            wavelink.QueueMode.loop: wavelink.QueueMode.loop_all,
            wavelink.QueueMode.loop_all: wavelink.QueueMode.normal,
        }
        self.player.queue.mode = mode_cycle.get(self.player.queue.mode, wavelink.QueueMode.normal)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Queue", emoji="📜", style=discord.ButtonStyle.success, row=1)
    async def queue_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = build_queue_embed(self.player)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class QueuePaginator(discord.ui.View):
    def __init__(self, player: wavelink.Player, *, per_page: int = 10):
        super().__init__(timeout=120)
        self.player = player
        self.page = 0
        self.per_page = per_page
        self.total_pages = max(1, (len(player.queue) + per_page - 1) // per_page)
        self._sync_buttons()

    def _sync_buttons(self) -> None:
        self.previous_page.disabled = self.page <= 0
        self.next_page.disabled = self.page >= self.total_pages - 1

    @discord.ui.button(label="Previous", emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.page = max(0, self.page - 1)
        self._sync_buttons()
        embed = build_queue_embed(self.player, page=self.page, per_page=self.per_page)
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Next", emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.page = min(self.total_pages - 1, self.page + 1)
        self._sync_buttons()
        embed = build_queue_embed(self.player, page=self.page, per_page=self.per_page)
        await interaction.response.edit_message(embed=embed, view=self)
