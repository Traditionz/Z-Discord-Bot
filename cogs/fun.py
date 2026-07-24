import random

import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder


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

    @commands.command(name="predict")
    @commands.guild_only()
    async def predict(self, ctx: commands.Context, *, question: str) -> None:
        """Answer a yes/no style question."""
        answer = random.choice(self.MAGIC_8_BALL)
        embed = (
            EmbedBuilder(title="Crystal Ball", color=Colors.DEFAULT)
            .add_field(name="Question", value=question, inline=False)
            .add_field(name="Answer", value=answer, inline=False)
            .build()
        )
        await ctx.send(embed=embed)

    @commands.command(name="end")
    @commands.guild_only()
    async def end(self, ctx: commands.Context, *, user: discord.User) -> None:
        """Playful 'end' command with a GIF."""
        embed = (
            EmbedBuilder(color=Colors.ERROR)
            .set_description(f"{ctx.author.mention} has annihilated {user.mention}")
            .set_image("attachment://kill.gif")
            .build()
        )
        file = discord.File("images/kill.gif", filename="kill.gif")
        await ctx.send(file=file, embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
