import asyncio


class MusicQueue(asyncio.Queue):

    def __init__(self):
        super().__init__()

    # Put song at the front.por of the queue.
    # Typically used when getting the previous played song.
    def appendLeft(self, song):
        self._queue.appendleft(song)
