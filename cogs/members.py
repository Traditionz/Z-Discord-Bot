import json
import logging
from pathlib import Path

import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder
from config import settings

logger = logging.getLogger(__name__)


class Members(commands.Cog):
    """Member information and profile commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.profiles_path: Path = settings.profiles_path

    def _load_profiles(self) -> dict:
        if not self.profiles_path.exists():
            return {}

        with self.profiles_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    @commands.command(name="joined", hidden=True)
    @commands.guild_only()
    async def joined(self, ctx: commands.Context, *, member: discord.Member) -> None:
        """Show when a member joined the server."""
        if member.joined_at is None:
            await ctx.send("Join date is unavailable for that member.")
            return

        embed = (
            EmbedBuilder(title=f"{member.display_name} joined", color=Colors.INFO)
            .set_description(f"<t:{int(member.joined_at.timestamp())}:F>")
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="profile", hidden=True)
    @commands.guild_only()
    async def profile(self, ctx: commands.Context, *, user: discord.User) -> None:
        """Show a stored member profile."""
        profiles = self._load_profiles()
        profile = profiles.get(str(user.id))

        if not profile:
            await ctx.send("User has no profile yet.")
            return

        bio_name = profile["bio"]["name"]
        color = int(profile["color"], 16)

        embed = (
            EmbedBuilder(
                title=f"{user.display_name}'s profile",
                description=bio_name,
                color=color,
            )
            .set_image(str(user.display_avatar.url))
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="say", hidden=True)
    @commands.guild_only()
    async def say(self, ctx: commands.Context, *, text: str) -> None:
        """Make the bot repeat a message in an embed."""
        embed = EmbedBuilder(title="Zi bot says:", description=text, color=Colors.PROFILE).build()
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Members(bot))
