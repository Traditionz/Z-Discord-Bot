import asyncio


class MusicQueue(asyncio.Queue):

    def __init__(self):
        super().__init__()
        # Stack contains played or skipped songs.
        # Used for the previous functionality.
        self.__prev_stack = []

    def add_to_prev(self, song):
        self.__prev_stack.append(song)

    def get_prev(self):
        return self.__prev_stack.pop()

    def show_prev(self):
        if self.is_empty_stack():
            return 0
        return self.__prev_stack[-1]

    def is_empty_stack(self):
        if len(self.__prev_stack) == 0:
            return True
        return False

    # Put song at the front.por of the queue.
    # Typically used when getting the previous played song.
    # TODO: remove this, and use original version
    def appendLeft(self, song):
        self._queue.appendleft(song)
