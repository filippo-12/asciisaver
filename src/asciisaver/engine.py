"""Engine: terminal, main loop, FPS, input and resizing."""

import curses
import math
import os
import time
from itertools import groupby

from .canvas import BOLD, Canvas

DEFAULT_FPS = 20
MAX_STEP = 0.1  # seconds: avoids jumps after the process was paused


class TerminalError(Exception):
    """The terminal cannot show the animation."""


def check_terminal():
    """Raise TerminalError if the animation could not start."""
    try:
        curses.setupterm()
        capable = curses.tigetstr("cup")
    except curses.error:
        capable = None
    if not capable:
        raise TerminalError("unsupported terminal (TERM=%s)"
                            % os.environ.get("TERM", ""))


def _xterm_rgb(index):
    """RGB (0-255) of an xterm palette index."""
    if index < 8:
        level = 205
        return tuple(level if index >> bit & 1 else 0 for bit in range(3))
    if index < 16:
        return tuple(255 if index >> bit & 1 else 80 for bit in range(3))
    if index < 232:
        index -= 16
        steps = (index // 36, index // 6 % 6, index % 6)
        return tuple(55 + 40 * s if s else 0 for s in steps)
    return (8 + 10 * (index - 232),) * 3


def _to_basic(index):
    """Closest of the 8 basic colors, never black."""
    if index < 8:
        return index or curses.COLOR_BLUE
    red, green, blue = _xterm_rgb(index)
    peak = max(red, green, blue)
    if peak < 110 and max(peak - red, peak - green, peak - blue) < 30:
        return curses.COLOR_BLUE  # dark grays: distant background
    return sum(1 << bit for bit, value in enumerate((red, green, blue))
               if value > peak * 0.6)


class _Palette:
    """Translates canvas colors into curses attributes."""

    def __init__(self, use_color):
        self._cache = {}
        self._pairs = {}
        self._color = use_color and curses.has_colors()
        if self._color:
            curses.start_color()

    def attr(self, value):
        if value not in self._cache:
            self._cache[value] = self._make(value & 255, bool(value & BOLD))
        return self._cache[value]

    def _make(self, color, bold):
        attr = curses.A_BOLD if bold else curses.A_NORMAL
        if not self._color:
            # Without color, dark shades become dim text.
            if not bold and max(_xterm_rgb(color)) < 110:
                attr = curses.A_DIM
            return attr
        if curses.COLORS < 256:
            color = _to_basic(color)
        if color not in self._pairs:
            number = len(self._pairs) + 1
            if number >= curses.COLOR_PAIRS:
                return attr
            curses.init_pair(number, color, curses.COLOR_BLACK)
            self._pairs[color] = number
        return attr | curses.color_pair(self._pairs[color])


class Engine:
    def __init__(self, style, speed=1.0, use_color=True):
        self.style = style
        self.speed = speed
        self.use_color = use_color
        fps = getattr(style, "fps", DEFAULT_FPS)
        if not 1 <= fps <= 60:
            raise ValueError("fps must be from 1 to 60")
        self.period = 1.0 / fps
        self.size = None

    def run(self, message="", on_ready=None):
        """Animate until a key is pressed, then restore the terminal.

        message: line shown at the bottom.
        on_ready: function called as soon as the terminal is initialized.
        """
        # If exported, these would pin curses to a fixed size.
        os.environ.pop("LINES", None)
        os.environ.pop("COLUMNS", None)
        check_terminal()
        screen = curses.initscr()
        try:
            if on_ready:
                on_ready()
            self._loop(screen, message)
            # Drop the rest of any sequence (arrow keys, pasted text).
            curses.napms(30)
            curses.flushinp()
        finally:
            try:
                curses.curs_set(1)
            except curses.error:
                pass
            finally:
                curses.endwin()

    def _loop(self, screen, message):
        curses.noecho()
        # raw: Ctrl+C, Ctrl+Z and Ctrl+\ arrive as ordinary keys too.
        curses.raw()
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        palette = _Palette(self.use_color)
        screen.bkgd(" ", palette.attr(7))

        canvas = shown = None
        previous = time.monotonic()
        while True:
            start = time.monotonic()
            height, width = screen.getmaxyx()
            if self.size != (width, height):
                self.size = (width, height)
                self.style.resize(width, height)
                canvas = None
            if canvas is None:
                canvas = Canvas(width, height)
                shown = None
                screen.clear()

            self.style.update(min(start - previous, MAX_STEP) * self.speed)
            previous = start
            canvas.clear()
            self.style.draw(canvas)
            if message:
                canvas.text(0, height - 1, message, 15, True)
            shown = self._show(screen, canvas, shown, palette)
            if self._key_pressed(screen, start + self.period):
                return

    @staticmethod
    def _show(screen, canvas, shown, palette):
        """Send only the changed rows to curses; return what is shown."""
        chars, attrs = canvas.chars, canvas.attrs
        for y in range(canvas.height):
            if shown and chars[y] == shown[0][y] and attrs[y] == shown[1][y]:
                continue
            row = "".join(chars[y])
            x = 0
            for value, run in groupby(attrs[y]):
                end = x + sum(1 for _ in run)
                try:
                    screen.addstr(y, x, row[x:end], palette.attr(value))
                except curses.error:
                    pass  # expected in the bottom right cell
                x = end
        screen.refresh()
        return chars, attrs

    @staticmethod
    def _key_pressed(screen, deadline):
        """Wait for the end of the frame; True if a key arrives."""
        while True:
            left = deadline - time.monotonic()
            screen.timeout(max(0, math.ceil(left * 1000)))
            key = screen.getch()
            if key not in (curses.ERR, curses.KEY_RESIZE):
                return True
            left = deadline - time.monotonic()
            if left <= 0:
                return False
            if key == curses.ERR:
                if not os.isatty(0):
                    raise TerminalError("the terminal was closed")
                # getch returned early: do not spin.
                time.sleep(min(left, 0.01))
