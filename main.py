import discord
from discord.ext import commands

startup_extensions = ["cogs.owner",
                      "cogs.members",
                      "cogs.test",
                      "cogs.music",
                      "cogs.fun",
                      "cogs.currency"]

bot = commands.Bot(command_prefix="%")

token = 'NzgyNzcyNjAzNTI1MTM2Mzk1.X8RDyw.Gc5TT4vQeoXCUNKrTV9tIxW7eWU'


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
