import asyncio
import logging

import discord
import wavelink
from discord.ext import commands

from config import settings
from database.connection import Database
from database.currency_repository import CurrencyRepository
from services.currency_service import CurrencyService

logger = logging.getLogger(__name__)

STARTUP_EXTENSIONS = [
    "cogs.utils",
    "cogs.members",
    "cogs.simple_examples",
    "cogs.fun",
    "cogs.pokemon",
    "cogs.currency",
    "cogs.music",
]


class Bot(commands.Bot):
    """Application entry point and shared service container."""

    currency: CurrencyService

    def __init__(self) -> None:
        discord.utils.setup_logging(level=logging.INFO)

        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        intents.members = True

        super().__init__(command_prefix=settings.command_prefix, intents=intents)
        self.owner_ids = {settings.owner_id}

        database = Database(settings.database_path)
        self.currency = CurrencyService(CurrencyRepository(database))

    async def setup_hook(self) -> None:
        """Connect Lavalink and load extensions."""
        nodes = [
            wavelink.Node(
                uri=f"http://{settings.lavalink_host}:{settings.lavalink_port}",
                password=settings.lavalink_password,
            )
        ]
        await wavelink.Pool.connect(nodes=nodes, client=self, cache_capacity=100)

        for extension in STARTUP_EXTENSIONS:
            try:
                await self.load_extension(extension)
                logger.info("Loaded cog: %s", extension)
            except Exception:
                logger.exception("Failed to load cog: %s", extension)

    async def on_ready(self) -> None:
        logger.info("Bot logged in as %s (%s)", self.user, self.user.id if self.user else "unknown")
        logger.info("Environment: %s", settings.bot_env)
        logger.info("Loaded %s cogs: %s", len(self.cogs), ", ".join(self.cogs.keys()))

    async def on_wavelink_node_ready(self, payload: wavelink.NodeReadyEventPayload) -> None:
        logger.info("Lavalink node connected: %s (resumed=%s)", payload.node, payload.resumed)


bot = Bot()


async def main() -> None:
    async with bot:
        await bot.start(settings.discord_token)


if __name__ == "__main__":
    asyncio.run(main())
