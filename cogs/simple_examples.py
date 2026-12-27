from __future__ import annotations

import logging

import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder

logger = logging.getLogger(__name__)


class SimpleExamples(commands.Cog):
    """Small examples useful when learning discord.py patterns."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="repeat", aliases=["copy", "mimic"])
    async def repeat(self, ctx: commands.Context, *, text: str) -> None:
        """Repeat the provided text."""
        await ctx.send(text, allowed_mentions=discord.AllowedMentions.none())

    @commands.command(name="+", aliases=["plus"])
    @commands.guild_only()
    async def addition(self, ctx: commands.Context, first: int, second: int) -> None:
        """Add two integers."""
        total = first + second
        embed = (
            EmbedBuilder(title="Addition", color=Colors.EXAMPLE)
            .set_description(f"The sum of **{first}** and **{second}** is **{total}**.")
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="embeds", hidden=True)
    @commands.guild_only()
    async def example_embed(self, ctx: commands.Context) -> None:
        """Demonstrate the shared embed builder."""
        embed = (
            EmbedBuilder(
                title="Example Embed",
                description="Showcasing the shared embed builder.\nSee the visualizer for more info.",
                color=Colors.EXAMPLE,
            )
            .set_author(
                name="MysterialPy",
                url="https://gist.github.com/MysterialPy/public",
                icon_url="https://i.imgur.com/ko5A30P.png",
            )
            .set_image("https://i.imgur.com/ko5A30P.png")
            .add_field(
                name="Embed Visualizer",
                value="[Click Here!](https://leovoel.github.io/embed-visualizer/)",
            )
            .add_field(name="Command Invoker", value=ctx.author.mention)
            .set_footer(text="Made in Python", icon_url="https://i.imgur.com/5BFecvA.png")
            .build()
        )
        await ctx.send(content="**A simple embed built with `EmbedBuilder`.**", embed=embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        """Log member bans for moderation visibility."""
        logger.info("%s (%s) was banned from %s (%s)", user.name, user.id, guild.name, guild.id)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SimpleExamples(bot))
