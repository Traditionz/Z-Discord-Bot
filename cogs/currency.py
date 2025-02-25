import discord
from discord.ext import commands

from cogs.repository.currency_repository import CurrencyRepository


class Currency(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.currency_db = CurrencyRepository()

    @commands.command(name='owner-adjust-coins', hidden=True)
    @commands.is_owner()
    async def owner_adjust_coins(self, ctx: commands.Context, user_id, amount):
        await ctx.send(embed=self.currency_db.admin_adjust_coins(user_id=user_id, amount=amount))

    @commands.command(name='owner-balance', hidden=True)
    @commands.is_owner()
    async def owner_user_balance(self, ctx, user_id):
        self.currency_db.get_balance(user_id=user_id)

        title = f"{user_id}'s balance"
        des = "Balance: " + str(self.currency_db.get_balance(user_id)) + " Coins"

        embed = discord.Embed(title=title,
                              description=des)

        await ctx.send(embed=embed)

    @commands.command(name='balance')
    @commands.guild_only()
    async def _balance(self, ctx: commands.Context):
        """Shows the amount of coins your account holds."""
        user_id = str(ctx.message.author.id)

        self.currency_db.create_user(user_id)

        title = f"{ctx.message.author.display_name}'s balance"
        des = "Balance: " + str(self.currency_db.get_balance(user_id)) + " Coins"

        embed = discord.Embed(title=title,
                              description=des)

        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Currency(bot))
