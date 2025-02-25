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
    "cogs.music",
    "cogs.fun",
    "cogs.pokemon",
    "cogs.currency"
]

token = os.environ.get("DISCORD_TOKEN")


class Bot(commands.Bot):
    def __init__(self) -> None:
        discord.utils.setup_logging(level=logging.INFO)
        intents: discord.Intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix=".", intents=intents)

    async def setup_hook(self) -> None:
        # nodes = [wavelink.Node(uri="http://localhost:433", password="youshallnotpass")]
        #
        # # cache_capacity is EXPERIMENTAL. Turn it off by passing None
        # await wavelink.Pool.connect(nodes=nodes, client=self, cache_capacity=None)

        # load extensions
        for extension in startup_extensions:
            try:
                await bot.load_extension(extension)
            except Exception as e:
                exc = '{}: {}'.format(type(e).__name__, e)
                print('Failed to load extension {}\n{}'.format(extension, exc))

    async def on_ready(self) -> None:
        logging.info("Logged in: %s | %s", self.user, self.user.id)
        logging.info("Bot is ready.")
        await self.change_presence(activity=discord.Game(name="in your server"))

    # @staticmethod
    # async def on_wavelink_node_ready(payload: wavelink.NodeReadyEventPayload) -> None:
    #     logging.info("Wavelink Node connected: %r | Resumed: %s", payload.node, payload.resumed)
    #
    # @staticmethod
    # async def on_wavelink_track_start(payload: wavelink.TrackStartEventPayload) -> None:
    #     player: wavelink.Player | None = payload.player
    #     if not player:
    #         # Handle edge cases...
    #         return
    #
    #     original: wavelink.Playable | None = payload.original
    #     track: wavelink.Playable = payload.track
    #
    #     embed: discord.Embed = discord.Embed(title="Now Playing")
    #     embed.description = f"**{track.title}** by `{track.author}`"
    #
    #     if track.artwork:
    #         embed.set_image(url=track.artwork)
    #
    #     if original and original.recommended:
    #         embed.description += f"\n\n`This track was recommended via {track.source}`"
    #
    #     if track.album.name:
    #         embed.add_field(name="Album", value=track.album.name)
    #
    #     await player.home.send(embed=embed)


bot = Bot()


async def main():
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    # subprocess.Popen(['java', '-jar', 'Lavalink.jar'])
    # time.sleep(5)
    asyncio.run(main())
