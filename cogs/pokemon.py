import random

import discord
import requests
from discord.ext import commands

from cogs.repository.currency import Currency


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

    def __init__(self, bot):
        self.bot = bot
        self.db = Currency()
        try:
            response = requests.get("https://pokeapi.co/api/v2/pokemon?limit=10000")
            self.POKEMON_DATA = response.json()
        except Exception as e:
            print(f"Error retrieving pokemon data. {str(e)}")

    @commands.command(name='balance')
    @commands.guild_only()
    async def _balance(self, ctx):
        """Shows the amount of coins your account holds."""
        user_id = str(ctx.message.author.id)

        self.db.create_user(user_id)

        title = ctx.message.author.display_name + "'s balance"
        des = "Balance: " + str(self.db.get_balance(user_id)) + " Coins"

        embed = discord.Embed(title=title,
                              description=des)

        await ctx.send(embed=embed)

    @commands.command(name='poke-guess')
    @commands.guild_only()
    async def _pokemon_guessing_game(self, ctx):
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

        pokemon_image_url = pokemon_data.get('sprites').get('front_default')
        embed.set_image(url=pokemon_image_url)

        await ctx.send(embed=embed)

        def check(m):
            pokemon_name_alts = pokemon_name.split("-")
            return m.content.lower() == pokemon_name_alts[0].lower() and m.channel == channel

        msg = await self.bot.wait_for('message', check=check)

        result_embed = self.db.give_coins(msg, 0, 50, False)

        await ctx.send(embed=result_embed)


async def setup(bot):
    await bot.add_cog(Pokemon(bot))
