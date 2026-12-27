from __future__ import annotations

import asyncio
import logging

import discord
import wavelink
from discord.ext import commands

from config import settings
from database.connection import Database
from database.currency_repository import CurrencyRepository
from helpers.command_errors import user_facing_command_error
from helpers.embeds import Colors, EmbedBuilder
from helpers.types import ZBot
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


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    discord.utils.setup_logging(handler=handler, level=logging.INFO)


class Bot(ZBot):
    """Application entry point and shared service container."""

    currency: CurrencyService

    def __init__(self) -> None:
        configure_logging()

        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        intents.members = True

        super().__init__(
            command_prefix=settings.command_prefix,
            intents=intents,
            help_command=commands.DefaultHelpCommand(
                no_category="General",
                dm_help=False,
                sort_commands=True,
                width=100,
            ),
        )
        if settings.owner_id:
            self.owner_ids = {settings.owner_id}

        database = Database(settings.database_path)
        self.currency = CurrencyService(CurrencyRepository(database))

    async def setup_hook(self) -> None:
        """Connect Lavalink (best-effort) and load extensions."""
        nodes = [
            wavelink.Node(
                uri=f"http://{settings.lavalink_host}:{settings.lavalink_port}",
                password=settings.lavalink_password,
            )
        ]
        try:
            await wavelink.Pool.connect(nodes=nodes, client=self, cache_capacity=100)
        except Exception:
            logger.exception(
                "Failed to connect to Lavalink at %s:%s. "
                "The bot will stay online; music commands will fail until Lavalink is reachable.",
                settings.lavalink_host,
                settings.lavalink_port,
            )

        for extension in STARTUP_EXTENSIONS:
            try:
                await self.load_extension(extension)
                logger.info("Loaded cog: %s", extension)
            except Exception:
                logger.exception("Failed to load cog: %s", extension)

    async def on_ready(self) -> None:
        user = self.user
        logger.info("Bot logged in as %s (%s)", user, user.id if user else "unknown")
        logger.info("Environment: %s", settings.bot_env)
        logger.info("Prefix: %s", settings.command_prefix)
        logger.info("Loaded %s cogs: %s", len(self.cogs), ", ".join(self.cogs.keys()))

        try:
            await self.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.listening,
                    name=f"{settings.command_prefix}help",
                )
            )
        except discord.HTTPException:
            logger.debug("Could not update presence", exc_info=True)

    async def on_wavelink_node_ready(self, payload: wavelink.NodeReadyEventPayload) -> None:
        logger.info("Lavalink node connected: %s (resumed=%s)", payload.node, payload.resumed)

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError) -> None:
        if ctx.command and ctx.command.has_error_handler():
            return
        if ctx.cog and ctx.cog.has_error_handler():
            return

        message = user_facing_command_error(error)
        if message is None:
            return

        if isinstance(error, commands.CommandInvokeError):
            logger.exception("Command %s raised an exception", ctx.command, exc_info=error.original)
        elif message.endswith("The error has been logged."):
            logger.exception("Unhandled command error in %s", ctx.command, exc_info=error)

        embed = EmbedBuilder(title="Command error", description=message, color=Colors.ERROR).build()
        try:
            await ctx.send(embed=embed)
        except discord.HTTPException:
            logger.debug("Failed to send command error reply", exc_info=True)

    async def close(self) -> None:
        closer = getattr(wavelink.Pool, "close", None)
        if callable(closer):
            try:
                await closer()
            except Exception:
                logger.debug("Wavelink pool already closed or failed to close", exc_info=True)
        await super().close()


bot = Bot()


async def main() -> None:
    async with bot:
        await bot.start(settings.discord_token)


if __name__ == "__main__":
    asyncio.run(main())
