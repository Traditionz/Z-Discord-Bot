import asyncio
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

token = os.environ.get("DISCORD_TOKEN")

command_prefix = "."
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=command_prefix, intents=intents, help_command=None)


@bot.event
async def on_ready():
    print("Bot is ready.")
    print("Bot user name " + bot.user.name)
    print("Bot user id " + str(bot.user.id))
    await bot.change_presence(activity=discord.Game(name="in your server"))
    print("----")


async def load_extensions():
    for extension in startup_extensions:
        try:
            await bot.load_extension(extension)
        except Exception as e:
            exc = '{}: {}'.format(type(e).__name__, e)
            print('Failed to load extension {}\n{}'.format(extension, exc))


async def main():
    async with bot:
        await load_extensions()
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
