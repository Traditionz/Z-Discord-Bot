from __future__ import annotations

import discord
from discord.ext import commands

from helpers.types import ZBot


class Currency(commands.Cog):
    """User-facing economy commands."""

    def __init__(self, bot: ZBot) -> None:
        self.bot = bot

    @commands.command(name="owner-adjust-coins", hidden=True)
    @commands.is_owner()
    async def owner_adjust_coins(
        self, ctx: commands.Context, user: discord.User, amount: float
    ) -> None:
        """Adjust a user's balance by ``amount`` (owner only)."""
        embed = self.bot.currency.admin_adjust(user.id, amount)
        await ctx.send(embed=embed)

    @commands.command(name="owner-balance", hidden=True)
    @commands.is_owner()
    async def owner_user_balance(self, ctx: commands.Context, user: discord.User) -> None:
        """Show another user's balance (owner only)."""
        embed = self.bot.currency.build_balance_embed(user)
        await ctx.send(embed=embed)

    @commands.command(name="balance")
    @commands.guild_only()
    async def balance(self, ctx: commands.Context) -> None:
        """Show how much currency your account holds."""
        embed = self.bot.currency.build_balance_embed(ctx.author)
        await ctx.send(embed=embed)

    @commands.command(name="leaderboard", aliases=["lb", "top"])
    @commands.guild_only()
    async def leaderboard(self, ctx: commands.Context, limit: int = 10) -> None:
        """Show the top balances (1-10)."""
        if limit < 1 or limit > 10:
            await ctx.send("⚠️ Limit must be between **1** and **10**.")
            return

        embed = self.bot.currency.build_leaderboard_embed(limit)
        await ctx.send(embed=embed)


async def setup(bot: ZBot) -> None:
    await bot.add_cog(Currency(bot))
