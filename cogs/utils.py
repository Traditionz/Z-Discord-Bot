from discord.ext import commands

from cogs.repository.currency_repository import CurrencyRepository


class Utils(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.currency_db = CurrencyRepository()

    # Hidden means it won't show up on the default help.
    @commands.command(name='owner-load', hidden=True)
    @commands.is_owner()
    async def owner_load_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Loads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.load_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-unload', hidden=True)
    @commands.is_owner()
    async def owner_unload_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Unloads a Module.
        Remember to use dot path. e.g: cogs.owner"""

        try:
            self.bot.unload_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-reload', hidden=True)
    @commands.is_owner()
    async def owner_reload_cog(self, ctx: commands.Context, *, cog: str):
        """Command which Reloads a Module.
        Remember to use dot path. e.g: cogs.owner"""
        try:
            await self.bot.reload_extension(cog)
        except Exception as e:
            await ctx.send(f'**`ERROR:`** {type(e).__name__} - {e}')
        else:
            await ctx.send('**`SUCCESS`**')

    @commands.command(name='owner-delete-msg', hidden=True)
    @commands.is_owner()
    async def owner_delete_message(self, ctx: commands.Context, delete_count=1):
        channel = ctx.message.channel
        messages = []
        async for message in channel.history(limit=delete_count):
            messages.append(message)

        await channel.delete_messages(messages)

    @commands.command(name='ping', hidden=True)
    @commands.guild_only()
    async def ping(self, ctx: commands.Context):
        await ctx.send(f"Bot's ping is: {round(self.bot.latency * 1000)} ms")


async def setup(bot):
    await bot.add_cog(Utils(bot))
