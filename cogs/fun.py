from __future__ import annotations

import random
from pathlib import Path

import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder, clip

KILL_GIF = Path("images/kill.gif")


class Fun(commands.Cog):
    """Lightweight fun commands."""

    MAGIC_8_BALL = (
        "It is certain.",
        "It is decidedly so.",
        "Without a doubt.",
        "Yes - definitely.",
        "You may rely on it.",
        "As I see it, yes.",
        "Most likely.",
        "Outlook good.",
        "Yes.",
        "Signs point to yes.",
        "Reply hazy, try again.",
        "Ask again later.",
        "Better not tell you now.",
        "Cannot predict now.",
        "Concentrate and ask again.",
        "Don't count on it.",
        "My reply is no.",
        "My sources say no.",
        "Outlook not so good.",
        "Very doubtful.",
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._kill_gif = KILL_GIF if KILL_GIF.is_file() else None

    @commands.command(name="predict")
    @commands.guild_only()
    async def predict(self, ctx: commands.Context, *, question: str) -> None:
        """Answer a yes/no style question."""
        answer = random.choice(self.MAGIC_8_BALL)
        embed = (
            EmbedBuilder(title="Crystal Ball", color=Colors.DEFAULT)
            .add_field(name="Question", value=clip(question, 1024) or "…", inline=False)
            .add_field(name="Answer", value=answer, inline=False)
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="end")
    @commands.guild_only()
    async def end(self, ctx: commands.Context, *, user: discord.User) -> None:
        """Playful 'end' command with a GIF."""
        builder = EmbedBuilder(color=Colors.ERROR).set_description(
            f"{ctx.author.mention} has annihilated {user.mention}"
        )
        if self._kill_gif is not None:
            builder.set_image("attachment://kill.gif")
            file = discord.File(self._kill_gif, filename="kill.gif")
            await ctx.send(file=file, embed=builder.build())
            return

        await ctx.send(embed=builder.build())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
