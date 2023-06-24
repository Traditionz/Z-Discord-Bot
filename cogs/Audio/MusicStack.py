class MusicStack:

    def __init__(self):
        # Used for the previous functionality.
        self.__prev_stack = []

    def add_to_prev(self, song):
        self.__prev_stack.append(song)

    def remove_prev(self):
        return self.__prev_stack.pop()

    def show_prev(self):
        if self.is_empty_stack():
            return 0
        return self.__prev_stack[-1]

    def is_empty_stack(self):
        if len(self.__prev_stack) == 0:
            return True
        return False

    def clear_stack(self):
        self.__prev_stack.clear()
