import json
import random
import sqlite3

import discord
from discord.ext import commands


class Currency(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.dbFile = "F:/SQLiteStudio/db/Currency.db"
        self.connection = None

    def createConnection(self):
        try:
            self.connection = sqlite3.connect(self.dbFile)
        except Exception as e:
            print(e)

    def checkIDExists(self, userID):
        self.createConnection()
        cur = self.connection.cursor()
        cur.execute("""SELECT ID FROM Coins WHERE ID=?""", [userID])
        result = cur.fetchone()

        if result:
            return True
        return False

    def getValues(self, userID):
        self.createConnection()
        cur = self.connection.cursor()
        cur.execute("""SELECT Balance FROM Coins WHERE ID=?""", [userID])
        amount = cur.fetchone()

        # Data is formatted like [("data1", "data2",)]
        return amount[0]

    def checkToCreateProfile(self, userID):
        check_result = self.checkIDExists(userID)

        if not check_result:
            sql = """INSERT INTO Coins VALUES(?,?)"""
            values = (userID, 0)

            self.createConnection()
            cur = self.connection.cursor()
            cur.execute(sql, values)
            self.connection.commit()

    def updateCoinData(self, userID, amount):
        self.createConnection()
        cur = self.connection.cursor()
        cur.execute("""UPDATE Coins SET Balance=Balance+? WHERE ID=?""", [amount, userID])
        self.connection.commit()

    def giveCoins(self, msgData, low=0, high=50, coinsRange=False):

        self.checkToCreateProfile(msgData.author.id)

        if not coinsRange:
            amount = high
        else:
            amount = random.randint(low, high)

        self.updateCoinData(msgData.author.id, amount)
        des = msgData.author.mention + " has been awarded " + str(amount) + " coins!"
        embed = discord.Embed(description=des)

        return embed

    @commands.command(name='balance')
    @commands.guild_only()
    async def _balance(self, ctx):
        """Shows the amount of coins your account holds."""
        userID = str(ctx.message.author.id)

        self.checkToCreateProfile(userID)

        title = ctx.message.author.display_name + "'s balance"
        des = "Balance: " + str(self.getValues(userID)) + " Coins"

        embed = discord.Embed(title=title,
                              description=des)

        await ctx.send(embed=embed)

    @commands.command(name='poke-guess')
    @commands.guild_only()
    async def _pokemon_guessing_game(self, ctx):
        """Guess the image of the Pokemon for coins."""
        reward = 50

        channel = ctx.message.channel

        with open("pokemon.json", "r") as f:
            contents = json.load(f)

        pokemon = random.choice(list(contents.values()))

        title = "Guess the Pokemon Name for " + str(reward) + " coins!"

        embed = discord.Embed(title=title)

        file = discord.File(pokemon["image"])
        url = "attachment://" + pokemon["image"]
        embed.set_image(url=url)

        await ctx.send(file=file, embed=embed)

        def check(m):
            return m.content.lower() == pokemon["answer"] and m.channel == channel

        msg = await self.bot.wait_for('message', check=check)

        resultEmbed = self.giveCoins(msg, 0, 50, False)

        await ctx.send(embed=resultEmbed)


async def setup(bot):
    await bot.add_cog(Currency(bot))
