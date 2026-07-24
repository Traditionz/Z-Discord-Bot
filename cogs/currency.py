import discord
from discord.ext import commands


class Currency(commands.Cog):
    """User-facing economy commands."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="owner-adjust-coins", hidden=True)
    @commands.is_owner()
    async def owner_adjust_coins(self, ctx: commands.Context, user_id: str, amount: float) -> None:
        embed = self.bot.currency.admin_adjust(user_id, amount)
        await ctx.send(embed=embed)

    @commands.command(name="owner-balance", hidden=True)
    @commands.is_owner()
    async def owner_user_balance(self, ctx: commands.Context, user_id: str) -> None:
        embed = self.bot.currency.build_balance_embed(user_id)
        await ctx.send(embed=embed)

    @commands.command(name="balance")
    @commands.guild_only()
    async def balance(self, ctx: commands.Context) -> None:
        """Show how many coins your account holds."""
        embed = self.bot.currency.build_balance_embed(ctx.author)
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Currency(bot))
