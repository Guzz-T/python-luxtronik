"""Terminal buffer and keyboard helpers for the watch scripts."""

import os
import shutil
import sys

if sys.platform == "win32":
    import msvcrt
else:
    import select
    import termios
    import tty





class UpdateScreen:
    """Render a scrolling, buffered terminal view and detect quit input."""

    if sys.platform == "win32":

        def init_key(self):
            """Set up keyboard input; no setup is needed on Windows."""
            pass

        def get_key(self):
            """Return one available key, mapping supported arrow keys."""
            try:
                if msvcrt.kbhit():
                    key = msvcrt.getch()
                    if key == b'\xe0': # special key
                        key2 = msvcrt.getch()
                        if key2 == b'H':
                            key = "up"
                        elif key2 == b'P':
                            key = "down"
                    else:
                        key = key.decode()
                    return key
            except Exception:
                pass
            return None

        def finalize_key(self):
            """Perform any required keyboard cleanup on Windows."""
            pass

    else:

        def init_key(self):
            """Save terminal settings and enable character-at-a-time input."""
            self._fd = sys.stdin.fileno()
            self._old_settings = termios.tcgetattr(self._fd)
            tty.setcbreak(self._fd)

        def get_key(self):
            """Read and return one character if keyboard input is available."""
            try:
                if select.select([sys.stdin], [], [], 0)[0]:
                    key = sys.stdin.read(1)
                    if key == "\x1b[A":
                        key = "up"
                    elif key == "\x1b[B":
                        key = "down"
                    return key
            except Exception:
                pass
            return None

        def finalize_key(self):
            """Restore the terminal settings saved by `init_key`."""
            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._old_settings)


    NUM_STATUS_LINES = 1

    def __init__(self, buffer_size):
        """Create a screen buffer with the given maximum number of lines."""
        self._buffer_size = buffer_size
        self._buffer = [""] * self._buffer_size
        self._offset = 0
        self._index = 0
        self._counter = 0
        self.init_key()

    def __del__(self):
        """Restore terminal keyboard settings when the screen is discarded."""
        self.finalize_key()

    def _safe_up(self, n):
        """Move the cursor up by at most the available terminal height."""
        _, rows = shutil.get_terminal_size()
        rows -= 1 # one for half lines
        n = min(n, rows)
        sys.stdout.write(f"\033[{n}A")
        sys.stdout.flush()

    def clear(self):
        """Reset the buffer and clear the terminal."""
        self._buffer = [""] * self._buffer_size
        self._offset = 0
        self._index = 0
        self._counter = 0
        os.system("cls" if os.name == "nt" else "clear")

    def write(self, text):
        """Append a line to the buffer if space remains."""
        if self._index < self._buffer_size:
            self._buffer[self._index] = text
            self._index += 1

    def get_visible_size(self):
        """Return terminal columns and rows available for buffered output."""
        cols, rows = shutil.get_terminal_size()
        rows -= 1 # one for half lines
        visible_rows = rows - self.NUM_STATUS_LINES
        return cols, visible_rows

    def update(self):
        """Render the visible buffer and the update/scroll status line."""
        cols, rows = self.get_visible_size()
        visible = self._buffer[self._offset : self._offset + rows]
        for line in visible:
            print(line[:cols] + "\033[0K") # clear residual line
        print(f"[Update: {self._counter}, Offset: {self._offset}]  up/down to scroll, q to quit" + "\033[0K")
        self._counter += 1

    def reset(self):
        """Prepare the screen for the next update without clearing its display."""
        # "clear" screen
        self._index = 0
        self._safe_up(self._buffer_size)

    def on_key_press(self, key):
        """Handle quit and scrolling keys; return whether to exit."""
        _, rows = self.get_visible_size()
        if key == "q":
            return True
        elif key == "down":
            self._offset = min(self._offset + self.NUM_STATUS_LINES, self._buffer_size - rows)
        elif key == "up":
            self._offset = max(self._offset - self.NUM_STATUS_LINES, 0)
        return False

    def process_keys(self, count):
        """Poll for up to `count` key events and return whether to exit."""
        do_exit = False
        # Repeat query user-input for smaller latency
        for i in range(count):
            key = self.get_key()
            if self.on_key_press(key):
                do_exit = True
                break
        return do_exit
