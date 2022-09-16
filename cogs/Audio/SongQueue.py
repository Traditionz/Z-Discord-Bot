import asyncio
import itertools
import random


class SongQueue(asyncio.Queue):

    def __getitem__(self, item):
        if isinstance(item, slice):
            # Return the first 10 items of the queue to display
            return list(itertools.islice(self._queue, item.start, item.stop, item.step))
        else:
            return self._queue[item]

    def __iter__(self):
        return self._queue.__iter__()

    def __len__(self):
        return self.qsize()

    def insertLeft(self, value):
        self._queue[0] = value

    def clear(self):
        self._queue.clear()

    def shuffle(self):
        random.shuffle(self._queue)

    def remove(self, index: int):
        del self._queue[index]

