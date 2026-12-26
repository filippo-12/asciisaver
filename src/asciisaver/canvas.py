"""Character grid the styles draw on."""

DEFAULT_COLOR = 7
BOLD = 256  # bit added to the color index


class Canvas:
    """Cells addressed by (x, y), with (0, 0) at the top left.

    Colors are xterm 256-color palette indices: the engine adapts them to
    what the terminal actually offers.
    """

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.chars = []
        self.attrs = []
        self.clear()

    def clear(self):
        self.chars = [[" "] * self.width for _ in range(self.height)]
        self.attrs = [[DEFAULT_COLOR] * self.width for _ in range(self.height)]

    def put(self, x, y, char, color=DEFAULT_COLOR, bold=False):
        """Write one character; does nothing outside the screen."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = char
            self.attrs[y][x] = color | BOLD if bold else color

    def text(self, x, y, string, color=DEFAULT_COLOR, bold=False):
        for offset, char in enumerate(string):
            self.put(x + offset, y, char, color, bold)

    def blit(self, other):
        """Copy another canvas of the same size."""
        self.chars = [row[:] for row in other.chars]
        self.attrs = [row[:] for row in other.attrs]
