import random

import discord
from discord.ext import commands


class Fun(commands.Cog):
    """SimpleCog"""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='predict')
    @commands.guild_only()
    async def _predict(self, ctx, *, question):
        """Provides a prediction to a question or statement."""
        responses = ["It is certain.",
                     "It is decidedly so.",
                     "Without a doubt.",
                     "Yes - Definitely.",
                     "You may rely on it.",
                     "As I see it, yes.",
                     "Most likely.",
                     "Outlook good.",
                     "Yes.",
                     "Signs point to yes.",
                     "Reply hazy, try again.",
                     "As again later.",
                     "Better not tell you now.",
                     "Cannot predict now.",
                     "Concentrate and ask again.",
                     "Don't count on it.",
                     "My reply is no.",
                     "My sources say no.",
                     "Outlook not so good.",
                     "Very doubtful."]

        await ctx.send(f"Question: {question}\nAnswer: {random.choice(responses)}")

    @commands.command(name='end')
    @commands.guild_only()
    async def _end(self, ctx, *, user: discord.User):
        """'End' someone."""

        embed = discord.Embed(description="{0} has annihilated {1}".format(ctx.message.author.mention, user.mention),
                              colour=0xFF0000)
        file = discord.File("images/kill.gif", filename="kill.gif")

        embed.set_image(url="attachment://images/kill.gif")
        await ctx.send(file=file, embed=embed)


async def setup(bot):
    await bot.add_cog(Fun(bot))
