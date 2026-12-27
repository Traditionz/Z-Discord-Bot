from __future__ import annotations

import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder


class Members(commands.Cog):
    """Member information commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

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
            .set_thumbnail(member.display_avatar.url)
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="say", hidden=True)
    @commands.guild_only()
    async def say(self, ctx: commands.Context, *, text: str) -> None:
        """Make the bot repeat a message in an embed."""
        embed = EmbedBuilder(title="Zi bot says:", description=text, color=Colors.PROFILE).build()
        await ctx.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Members(bot))
