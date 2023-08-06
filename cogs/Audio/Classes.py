from dataclasses import dataclass
from typing import Union

from wavelink import (SoundCloudTrack, YouTubeMusicTrack, YouTubePlaylist,
                      YouTubeTrack)
from wavelink.ext.spotify import SpotifyTrack

Provider = Union[
    YouTubeTrack, YouTubePlaylist, YouTubeMusicTrack, SoundCloudTrack, SpotifyTrack
]


@dataclass
class Emojis:
    """Queue pages"""
    PREV = "⬅️"
    NEXT = "➡️"
    FIRST = "⏮️"
    LAST = "⏭️"

    """Menu"""
    PAUSE = "⏸"
    PLAY = "▶"
    PREVIOUS = "⏮"
    SKIP = "⏭"
    STOP = "⏹"
    PLAY_PAUSE = "⏯"


@dataclass
class Loop:
    NONE = "NONE"
    CURRENT = "CURRENT"
    PLAYLIST = "PLAYLIST"

    TYPES = [NONE, CURRENT, PLAYLIST]
