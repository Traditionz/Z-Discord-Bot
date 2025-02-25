import random
import requests

import discord
from discord.ext import commands

from cogs.repository.currency_repository import CurrencyRepository


class Pokemon(commands.Cog):
    """
        Pokemon data sample:
        {
            "count": 1304,
            "next": null,
            "previous": null,
            "results": [
                {
                    "name": "bulbasaur",
                    "url": "https://pokeapi.co/api/v2/pokemon/1/"
                },
                {
                    "name": "ivysaur",
                    "url": "https://pokeapi.co/api/v2/pokemon/2/"
                }
            ]
        }
    """
    POKEMON_DATA = None
    SPRITE_POSITION = [
        "front_default",
        "back_default"
    ]

    def __init__(self, bot):
        self.bot = bot
        self.currency_db = CurrencyRepository()
        try:
            response = requests.get("https://pokeapi.co/api/v2/pokemon?limit=10000")
            self.POKEMON_DATA = response.json()
        except Exception as e:
            print(f"Error retrieving pokemon data. {str(e)}")


    @commands.command(name='poke-guess')
    @commands.guild_only()
    async def _pokemon_guessing_game(self, ctx: commands.Context):
        """Guess the image of the Pokemon for coins."""
        reward = 50

        channel = ctx.message.channel

        if self.POKEMON_DATA is None:
            return ctx.send(f"{ctx.author.mention} - No Pokemon data available at this time.")

        pokemon_name_url = random.choice(self.POKEMON_DATA.get('results'))

        title = "Guess the Pokemon Name for " + str(reward) + " coins!"

        embed = discord.Embed(title=title)

        pokemon_name = pokemon_name_url.get('name')
        pokemon_url = pokemon_name_url.get('url')
        response = requests.get(pokemon_url)
        pokemon_data = response.json()
        pokemon_image_url = pokemon_data.get('sprites').get(random.choice(self.SPRITE_POSITION))
        embed.set_image(url=pokemon_image_url)

        await ctx.send(embed=embed)

        def check(m):
            pokemon_name_alts = pokemon_name.split("-")
            return m.content.lower() == pokemon_name_alts[0].lower() and m.channel == channel

        msg = await self.bot.wait_for('message', check=check)

        result_embed = self.currency_db.give_coins(msg_data=msg, low=0, high=reward, coins_range=False)

        await ctx.send(embed=result_embed)


async def setup(bot):
    await bot.add_cog(Pokemon(bot))
