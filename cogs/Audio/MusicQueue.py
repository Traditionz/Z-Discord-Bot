import asyncio


class MusicQueue(asyncio.Queue):

    def __init__(self):
        super().__init__()

    # Put a song at the front of the queue.
    # Typically used when getting the previous played song.
    def append_left(self, song):
        self._queue.appendleft(song)

    def remove(self, i):
        del self._queue[i]

    def get_queue(self):
        return self._queue
