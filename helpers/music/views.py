from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import discord
import wavelink

from helpers.music.embeds import build_now_playing_embed, build_queue_embed
from helpers.music.utils import clamp_volume_percent, user_volume, wavelink_volume

if TYPE_CHECKING:
    from cogs.music import Music
    from helpers.music.player import MusicPlayer

logger = logging.getLogger(__name__)


def pause_control_state(paused: bool) -> tuple[str, str]:
    """Emoji and label for the pause/resume button."""
    if paused:
        return "▶️", "Resume"
    return "⏸️", "Pause"


class MusicControlView(discord.ui.View):
    """Persistent-style control panel with emoji buttons."""

    def __init__(self, player: MusicPlayer, cog: Music):
        super().__init__(timeout=None)
        self.player = player
        self.cog = cog
        # Rebuilds must mirror live player state (emoji/label do not carry across messages).
        self._sync_pause_control()

    def _sync_pause_control(self) -> None:
        emoji, label = pause_control_state(self.player.paused)
        self.pause_button.emoji = emoji
        self.pause_button.label = label

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        user = interaction.user
        voice = getattr(user, "voice", None)
        user_channel = getattr(voice, "channel", None) if voice else None
        if not interaction.guild or not isinstance(user, discord.Member) or user_channel is None:
            await interaction.response.send_message(
                "🎧 Join my voice channel to use these controls.",
                ephemeral=True,
            )
            return False

        if self.player.channel and user_channel != self.player.channel:
            await interaction.response.send_message(
                "🔒 You must be in the same voice channel.",
                ephemeral=True,
            )
            return False

        return True

    async def _refresh_controller(self, interaction: discord.Interaction) -> None:
        embed = build_now_playing_embed(self.player)
        try:
            if self.player.controller_message:
                await self.player.controller_message.edit(embed=embed, view=self)
            elif not interaction.response.is_done():
                await interaction.response.edit_message(embed=embed, view=self)
        except discord.HTTPException:
            logger.debug("Could not refresh music controller", exc_info=True)

    async def _fail(self, interaction: discord.Interaction, text: str) -> None:
        if interaction.response.is_done():
            try:
                await interaction.followup.send(text, ephemeral=True)
            except discord.HTTPException:
                pass
            return
        try:
            await interaction.response.send_message(text, ephemeral=True)
        except discord.HTTPException:
            pass

    @discord.ui.button(label="Rewind", emoji="⏪", style=discord.ButtonStyle.secondary, row=0)
    async def rewind_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.seek_relative(self.player, -10)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Pause", emoji="⏯️", style=discord.ButtonStyle.primary, row=0)
    async def pause_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if not self.player.current:
            await self._fail(interaction, "🎵 Nothing is playing.")
            return
        await self.player.pause(not self.player.paused)
        self._sync_pause_control()
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Skip", emoji="⏭️", style=discord.ButtonStyle.secondary, row=0)
    async def skip_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if not self.player.playing and self.player.queue.is_empty:
            await self._fail(interaction, "📭 Nothing to skip.")
            return
        next_track = await self.player.skip_current()
        await interaction.response.defer()
        await self.cog._after_skip(self.player, next_track)

    @discord.ui.button(label="Forward", emoji="⏩", style=discord.ButtonStyle.secondary, row=0)
    async def forward_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await self.cog.seek_relative(self.player, 10)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Stop", emoji="⏹️", style=discord.ButtonStyle.danger, row=0)
    async def stop_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        await interaction.response.defer()
        await self.cog._delete_controller(self.player)
        await self.player.full_stop()

    @discord.ui.button(label="Vol -", emoji="🔉", style=discord.ButtonStyle.secondary, row=1)
    async def volume_down(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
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
    async def shuffle_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if self.player.queue.is_empty:
            await self._fail(interaction, "📭 Queue is empty.")
            return
        self.player.queue.shuffle()
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Loop", emoji="🔁", style=discord.ButtonStyle.secondary, row=1)
    async def loop_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        mode_cycle = {
            wavelink.QueueMode.normal: wavelink.QueueMode.loop,
            wavelink.QueueMode.loop: wavelink.QueueMode.loop_all,
            wavelink.QueueMode.loop_all: wavelink.QueueMode.normal,
        }
        self.player.queue.mode = mode_cycle.get(self.player.queue.mode, wavelink.QueueMode.normal)
        await interaction.response.defer()
        await self._refresh_controller(interaction)

    @discord.ui.button(label="Queue", emoji="📜", style=discord.ButtonStyle.success, row=1)
    async def queue_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        embed = build_queue_embed(self.player)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class QueuePaginator(discord.ui.View):
    def __init__(self, player: wavelink.Player, *, per_page: int = 10):
        super().__init__(timeout=120)
        self.player = player
        self.page = 0
        self.per_page = per_page
        self._sync_buttons()

    def _page_count(self) -> int:
        return max(1, (len(self.player.queue) + self.per_page - 1) // self.per_page)

    def _sync_buttons(self) -> None:
        total_pages = self._page_count()
        self.page = min(self.page, total_pages - 1)
        self.previous_page.disabled = self.page <= 0
        self.next_page.disabled = self.page >= total_pages - 1

    async def _render(self, interaction: discord.Interaction) -> None:
        self._sync_buttons()
        embed = build_queue_embed(self.player, page=self.page, per_page=self.per_page)
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Previous", emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous_page(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        self.page = max(0, self.page - 1)
        await self._render(interaction)

    @discord.ui.button(label="Next", emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.page = min(self._page_count() - 1, self.page + 1)
        await self._render(interaction)
