import json

import discord
from discord.ext import commands


class Members(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="joined", hidden=True)
    @commands.guild_only()
    async def _joined(self, ctx, *, member: discord.Member):
        """Says when a member joined."""
        await ctx.send(f'{member.display_name} joined on {member.joined_at}')

    @commands.command(name="profile", hidden=True)
    @commands.guild_only()
    async def _profile(self, ctx, *, user: discord.User):
        """Says when a member's profile."""

        sender_id = str(user.id)
        title = user.display_name + "'s profile"

        with open("profiles.json", "r") as f:
            contents = json.load(f)

        if sender_id not in contents:
            await ctx.send("User has no profile yet.")
        else:

            name = contents[sender_id]["bio"]["name"]
            color = int(contents[sender_id]["color"], 16)
            pfp = user.display_avatar

            embed = discord.Embed(title=title,
                                  description=name,
                                  colour=discord.Colour(color))

            embed.set_image(url=pfp)

            await ctx.send(embed=embed)

    @commands.command(name="say", hidden=True)
    @commands.guild_only()
    async def _say(self, ctx, *, text):
        """Repeat a member"""
        embed = discord.Embed(title="Zi bot says:",
                              description=text,
                              colour=0xffc0cb)

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Members(bot))
