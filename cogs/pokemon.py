from __future__ import annotations

import asyncio
import logging
import random

import aiohttp
import discord
from discord.ext import commands

from helpers.embeds import Colors, EmbedBuilder
from helpers.types import ZBot

logger = logging.getLogger(__name__)
POKEAPI_LIST_URL = "https://pokeapi.co/api/v2/pokemon?limit=10000"
HTTP_TIMEOUT = aiohttp.ClientTimeout(total=15)


def normalize_guess(text: str) -> str:
    return " ".join(text.strip().lower().replace("-", " ").split())


def matches_pokemon_guess(guess: str, pokemon_name: str) -> bool:
    """Accept the full species name, hyphen-stripped form, or the base form."""
    cleaned = normalize_guess(guess)
    if not cleaned:
        return False
    name = pokemon_name.lower()
    candidates = {
        normalize_guess(name),
        normalize_guess(name.split("-")[0]),
        name.replace("-", ""),
    }
    return cleaned in candidates or cleaned.replace(" ", "") in {
        name.replace("-", ""),
        name.split("-")[0],
    }


class Pokemon(commands.Cog):
    """Pokemon guessing mini-game."""

    SPRITE_POSITIONS = ("front_default", "back_default")

    def __init__(self, bot: ZBot) -> None:
        self.bot = bot
        self.pokemon_names: list[dict[str, str]] = []
        self._session: aiohttp.ClientSession | None = None
        self._active_channels: set[int] = set()

    async def cog_load(self) -> None:
        """Fetch the Pokemon index once when the cog loads."""
        self._session = aiohttp.ClientSession(timeout=HTTP_TIMEOUT)
        await self._load_index()

    async def cog_unload(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None

    def _http(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=HTTP_TIMEOUT)
        return self._session

    async def _load_index(self) -> bool:
        try:
            async with self._http().get(POKEAPI_LIST_URL) as response:
                response.raise_for_status()
                payload = await response.json()
                self.pokemon_names = payload.get("results", [])
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            logger.exception("Failed to load Pokemon data from PokeAPI")
            return False
        return bool(self.pokemon_names)

    @commands.command(name="poke-guess")
    @commands.guild_only()
    @commands.cooldown(1, 5, commands.BucketType.channel)
    async def pokemon_guessing_game(self, ctx: commands.Context) -> None:
        """Guess the Pokemon image to earn currency."""
        reward = 50
        channel_id = ctx.channel.id

        if channel_id in self._active_channels:
            await ctx.send(
                f"{ctx.author.mention} — a guessing game is already running in this channel."
            )
            return

        if not self.pokemon_names and not await self._load_index():
            await ctx.send(f"{ctx.author.mention} — No Pokemon data available at this time.")
            return

        selected = random.choice(self.pokemon_names)
        pokemon_name = selected["name"]
        pokemon_url = selected["url"]
        prize = self.bot.currency.format_amount(reward)

        prompt = EmbedBuilder(
            title=f"Guess the Pokémon for {prize}!",
            description="Type the name in chat. You have **60 seconds**.",
            color=Colors.INFO,
        ).build()

        self._active_channels.add(channel_id)
        try:
            try:
                async with self._http().get(pokemon_url) as response:
                    response.raise_for_status()
                    pokemon_data = await response.json()
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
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
                if message.author.bot:
                    return False
                if message.channel.id != channel_id:
                    return False
                return matches_pokemon_guess(message.content, pokemon_name)

            try:
                winning_message = await self.bot.wait_for("message", check=check, timeout=60.0)
            except asyncio.TimeoutError:
                reveal = EmbedBuilder(
                    title="Time's up!",
                    description=f"The Pokémon was **{pokemon_name.replace('-', ' ').title()}**.",
                    color=Colors.WARNING,
                ).build()
                await ctx.send(embed=reveal)
                return

            reward_embed = self.bot.currency.award_coins(
                winning_message.author,
                amount=reward,
            )
            await ctx.send(embed=reward_embed)
        finally:
            self._active_channels.discard(channel_id)


async def setup(bot: ZBot) -> None:
    await bot.add_cog(Pokemon(bot))
