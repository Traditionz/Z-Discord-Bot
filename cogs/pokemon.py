import asyncio
import logging
import random

import aiohttp
import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder

logger = logging.getLogger(__name__)
POKEAPI_LIST_URL = "https://pokeapi.co/api/v2/pokemon?limit=10000"


class Pokemon(commands.Cog):
    """Pokemon guessing mini-game."""

    SPRITE_POSITIONS = ("front_default", "back_default")

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.pokemon_names: list[dict[str, str]] = []

    async def cog_load(self) -> None:
        """Fetch the Pokemon index once when the cog loads."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(POKEAPI_LIST_URL) as response:
                    response.raise_for_status()
                    payload = await response.json()
                    self.pokemon_names = payload.get("results", [])
        except aiohttp.ClientError:
            logger.exception("Failed to load Pokemon data from PokeAPI")

    @commands.command(name="poke-guess")
    @commands.guild_only()
    async def pokemon_guessing_game(self, ctx: commands.Context) -> None:
        """Guess the Pokemon image to earn currency."""
        reward = 50

        if not self.pokemon_names:
            await ctx.send(f"{ctx.author.mention} - No Pokemon data available at this time.")
            return

        selected = random.choice(self.pokemon_names)
        pokemon_name = selected["name"]
        pokemon_url = selected["url"]
        prize = self.bot.currency.format_amount(reward)

        prompt = EmbedBuilder(
            title=f"Guess the Pokemon name for {prize}!",
            color=Colors.INFO,
        ).build()

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(pokemon_url) as response:
                    response.raise_for_status()
                    pokemon_data = await response.json()
        except aiohttp.ClientError:
            await ctx.send("Could not load Pokemon details. Try again later.")
            return

        sprites = pokemon_data.get("sprites", {})
        sprite_key = random.choice(self.SPRITE_POSITIONS)
        image_url = sprites.get(sprite_key)

        if not image_url:
            await ctx.send("Could not find a sprite for that Pokemon.")
            return

        prompt.set_image(url=image_url)
        await ctx.send(embed=prompt)

        def check(message: discord.Message) -> bool:
            guess = message.content.lower()
            base_name = pokemon_name.split("-")[0].lower()
            return guess == base_name and message.channel == ctx.channel

        try:
            winning_message = await self.bot.wait_for("message", check=check, timeout=60.0)
        except asyncio.TimeoutError:
            reveal = EmbedBuilder(
                title="Time's up!",
                description=f"The Pokemon was **{pokemon_name.title()}**.",
                color=Colors.WARNING,
            ).build()
            await ctx.send(embed=reveal)
            return

        reward_embed = self.bot.currency.award_coins(
            winning_message.author,
            amount=reward,
        )
        await ctx.send(embed=reward_embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Pokemon(bot))
