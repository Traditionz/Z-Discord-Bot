import discord
from discord.ext import commands


class OwnerCog(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # Hidden means it won't show up on the default help.
    @commands.command(name='load', hidden=True)
    @commands.is_owner()
    async def load_cog(self, ctx, *, cog: str):
        """Command which Loads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.load_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='unload', hidden=True)
    @commands.is_owner()
    async def unload_cog(self, ctx, *, cog: str):
        """Command which Unloads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.unload_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='reload', hidden=True)
    @commands.is_owner()
    async def reload_cog(self, ctx, *, cog: str):
        """Command which Reloads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.unload_extension(cog)
            self.bot.load_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='getBotPing', hidden=True)
    @commands.is_owner()
    async def getBotPing(self, ctx):
        await ctx.send("The bot's ping is {0} ms".format(round(self.bot.latency, 1)))

    @commands.command(name='deleteMsg', hidden=True)
    @commands.is_owner()
    async def deleteMessage(self, ctx, delete_count=1):
        channel = ctx.message.channel
        messages = []
        async for message in channel.history(limit=delete_count):
            messages.append(message)

        await channel.delete_messages(messages)

    @commands.command(name='ping', hidden=True)
    @commands.guild_only()
    async def _ping(self, ctx):
        await ctx.send(f"My ping is: {round(self.bot.latency * 1000)} ms")


def setup(bot):
    bot.add_cog(OwnerCog(bot))
