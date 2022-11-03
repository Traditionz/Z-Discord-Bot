import wavelink
from discord.ext import commands

from cogs.Audio.Classes import Loop
from cogs.Audio.Errors import (InvalidLoopMode, MustBeSameChannel, NotConnectedToVoice,
                               NotEnoughSong, NothingIsPlaying, PlayerNotConnected)
from cogs.Audio.AudioPlayer import AudioPlayer


class MusicEvents(commands.Cog):

    def __init__(self, bot) -> None:
        self.bot = bot


