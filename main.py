import asyncio
import logging
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

startup_extensions = [
    "cogs.utils",
    "cogs.members",
    "cogs.test",
    "cogs.fun",
    "cogs.pokemon",
    "cogs.currency",
    "cogs.utils"
]

token = os.environ.get("DISCORD_TOKEN")


class Bot(commands.Bot):
    def __init__(self) -> None:
        discord.utils.setup_logging(level=logging.INFO)
        intents: discord.Intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix=".", intents=intents)
        self.logger = logging.getLogger(__name__)

    async def setup_hook(self):
        """Load all cogs on startup"""
        for extension in startup_extensions:
            try:
                await self.load_extension(extension)
                self.logger.info(f"✅ Loaded cog: {extension}")
            except Exception as e:
                self.logger.error(f"❌ Failed to load cog {extension}: {e}")

    async def on_ready(self):
        """Called when the bot is ready"""
        self.logger.info(f"🤖 Bot logged in as {self.user}")
        self.logger.info(f"📋 Loaded {len(self.cogs)} cogs: {', '.join(self.cogs.keys())}")

bot = Bot()


async def main():
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
