import os
import discord

from dotenv import load_dotenv
from discord.ext import commands

load_dotenv()

startup_extensions = ["cogs.Owner",
                      "cogs.Members",
                      "cogs.Test",
                      "cogs.Music",
                      "cogs.Fun",
                      "cogs.Currency"]

bot = commands.Bot(command_prefix="%")

token = os.environ.get("DISCORD_TOKEN")


@bot.event
async def on_ready():
    print("Bot is ready.")
    print("Bot user name " + bot.user.name)
    print("Bot user id " + str(bot.user.id))
    await bot.change_presence(activity=discord.Game(name="in your server"))
    print("----")


if __name__ == "__main__":
    for extension in startup_extensions:
        try:
            bot.load_extension(extension)
        except Exception as e:
            exc = '{}: {}'.format(type(e).__name__, e)
            print('Failed to load extension {}\n{}'.format(extension, exc))

    bot.run(token, bot=True, reconnect=True)
