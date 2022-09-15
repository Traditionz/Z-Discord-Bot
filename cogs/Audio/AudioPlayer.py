import asyncio

from async_timeout import timeout
from discord.ext import commands

from cogs.Audio.Song import Song
from cogs.Audio.SongQueue import SongQueue
from cogs.Audio.YTDLSource import YTDLSource


class AudioPlayer:

    def __init__(self, bot: commands.Bot, ctx: commands.Context):
        self.bot = bot
        self._ctx = ctx

        self.started_playing = False
        self.current = None
        self.voice = None
        self.next = asyncio.Event()
        self.songs = SongQueue()

        self._loop = False
        self._volume = 0.5
        self.skip_votes = set()

    @property
    def loop(self):
        return self._loop

    @loop.setter
    def loop(self, value: bool):
        self._loop = value

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, value: float):
        self._volume = value

    @property
    def is_playing(self):
        return self.voice and self.current

    def begin(self):
        self.started_playing = True
        self.bot.loop.create_task(self.audio_player_task())

    async def audio_player_task(self):
        while True:
            self.next.clear()

            try:
                async with timeout(180):  # 3 minutes
                    self.current = await self.songs.get()
                    if self.loop:
                        await self.songs.put(self.current)
                    # renew the music so the source doesn't expire
                    new_source = await YTDLSource.create_source(self._ctx, None,
                                                                self.current.source.url,
                                                                loop=self.bot.loop)
                    renewed = Song(new_source)
                    self.current = renewed
            except asyncio.TimeoutError:
                self.bot.loop.create_task(self.end())
                return

            self.current.source.volume = self._volume

            self.voice.play(self.current.source, after=self.play_next_song)
            await self.current.source.channel.send(embed=self.current.create_embed())

            await self.next.wait()

    def play_next_song(self, error=None):
        if error:
            print(str(error))

        self.next.set()

    def skip(self, index):
        self.skip_votes.clear()

        for i in range(index - 1):
            self.current = self.songs.get_nowait()
        # This stop uses audio_client's stop
        self.voice.stop()

    def reset(self):
        self.songs.clear()
        self.started_playing = False

    async def end(self):
        self.reset()

        if self.voice:
            await self.voice.disconnect()
            self.voice = None
