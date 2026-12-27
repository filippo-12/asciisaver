"""Tux strolling through the snow: what he types on his laptop happens."""

import math
import random

from ..canvas import Canvas

WALK_SPEED = 3.0        # cells per second
SLIDE_SPEED = 8.0
STRIDE = 2.0            # cells between one step and the next
WALK_TIME = (6, 12)     # seconds between one break and the next
SLIDE_CHANCE = 0.2      # odds that a break is a slide on the belly
PRINT_LIFE = 40.0       # seconds before the snow fills a footprint
FLAKE_DENSITY = 1 / 80  # flakes per cell in normal weather
KEYS_PER_SECOND = 8.0
FADE = 3.0              # seconds an effect takes to come and go

# Commands: (typed, answer, effect, seconds it lasts).
COMMANDS = (
    ("make snow", "[100%] Built target snow", "snow", 45),
    ("systemctl stop snow", "Stopped snow.service", "calm", 30),
    ("systemctl start aurora", "Started aurora.service", "aurora", 70),
    ("./meteors --shower &", "[1] 1337", "meteors", 25),
    ("echo 1 > /dev/xmas", "tree lights: on", "lights", 70),
    ("mount /dev/moon /sky", "moon mounted (full)", "moon", 70),
    ("git clone tux.git", "Cloning into 'tux-jr'... done.", "junior", 70),
    ("ping -c1 northwind", "64 bytes from northwind", "wind", 30),
    ("redshift -O 2700", "Color temperature: 2700K", "warm", 40),
    ("cmatrix", "Wake up, Tux...", "matrix", 25),
    ("sl", "you meant ls. Enjoy the train", "train", 1),
)
OPPOSITES = {"snow": "calm", "matrix": "calm", "calm": "snow"}

# Sprites face right. The color of a cell depends on its character; the
# spaces between the first and the last character of a row are opaque, and so
# is one cell on either side, to stand out against the landscape.
TUX_COLORS = {
    "#": (240, False),   # back
    "%": (246, False),   # flipper
    ":": (255, False),   # belly
    ".": (240, False),
    "'": (240, False),
    "~": (160, True),    # scarf
    "o": (231, True),    # eye
    "-": (250, False),   # closed eye
    "=": (214, True),    # beak and feet
    ">": (214, True),
    "_": (252, True),    # laptop
    "[": (252, True),
    "]": (252, True),
    "/": (117, True),    # screen
}

STAND = ("    .###.   ",
         "   ###:o:.  ",
         "   ###::==> ",
         "  ~~~~~~~~  ",
         "  ~##%:::.  ",
         " ####%:::::.",
         " ####%::::::",
         " '###%:::::'",
         "   '##:::'  ",
         "    == ==   ")
STEP = ("     .###.  ",
        "    ###:o:. ",
        "    ###::==>",
        " ~~~~~~~~~  ",
        "  ##%#::::. ",
        " ##%##:::::.",
        " #%###::::::",
        " '####:::::'",
        "   '##:::'  ",
        "   ==   ==  ")
SIT = ("    .###.            ",
       "   ###:o:.           ",
       "   ###::==>          ",
       "  ~~~~~~~~           ",
       "  ~##%:::..          ",
       " ####%:::::.         ",
       " ####%:::::::.       ",
       " '####::::::::==     ")
REACH = SIT[:4] + ("  ~#%#::::.          ",
                   " #%%##:::::.         ",
                   "[_]###:::::::.       ",
                   " '####::::::::==     ")
CLOSED = SIT[:5] + (" ####%%%[_____]      ",
                    " #####:::::::.       ",
                    " '####::::::::==     ")
OPENING = SIT[:4] + ("  ~##%:::.. __       ",
                     " ####%%%_____/       ",
                     " #####:::::::.       ",
                     " '####::::::::==     ")
TYPING = tuple(
    SIT[:3] + ("  ~~~~~~~~     /     ",
               "  ~##%:::..   /      ",
               " ####%%" + hands + "____/       ",
               " #####:::::::.       ",
               " '####::::::::==     ")
    for hands in ("%_", "_%"))
SLIDE = ("              .###.   ",
         "  .##########~~##:o:.  ",
         "==####%%%%%%#~~#::===>",
         "==:::::::::::::::::'  ")

# For low terminals, and for Tux junior.
SMALL_STAND = ("  .#. ",
               "  #o=>",
               " #%::.",
               " '=='=")
SMALL_STEP = ("  .#. ",
              "  #o=>",
              " %#::.",
              " ='=='")
SMALL_SIT = ("  .#.     ",
             "  #o=>    ",
             " #%:::==  ")
SMALL_CLOSED = ("  .#.     ",
                "  #o=>    ",
                " #%%[__]  ")
SMALL_TYPING = ("  .#.     ",
                "  #o=>  / ",
                " #%%___/  ")

# Things along the way: (sprite, colors, default color).
CABIN = (("   ______[]__  ",
          "  /::::::::::\\ ",
          " /::::::::::::\\",
          "  |  _   ##  |",
          "  | | |  ##  |",
          "  |_|_|______|"),
         {":": 252, "/": 254, "\\": 254, "#": 221, "[": 131, "]": 131}, 137)
SNOWMAN = (("   _#_   ",
            "  ('v')  ",
            " -( : )- ",
            " (__:__) "),
           {"#": 245, "v": 208, "-": 137, "'": 250, ":": 245}, 255)
IGLOO = (("    .-----.     ",
          "  .'_|__|_ '.   ",
          " /__|__|__|_.-. ",
          "/_|__|__|__|| | "), {}, 110)
LAMP = ((" .-. ",
         " |O| ",
         " '-' ",
         "  |  ",
         "  |  ",
         " _|_ "), {"O": 228}, 244)


def _sign(text):
    return ((" " + "_" * (len(text) + 2) + " ",
             "| " + text + " >",
             "|" + "_" * (len(text) + 2) + "|",
             " " * (len(text) // 2 + 1) + "||"),
            {"_": 137, "|": 137, ">": 137}, 223)


PROPS = (CABIN, SNOWMAN, LAMP, _sign("/home"), IGLOO, _sign("/dev/snow"), LAMP,
         CABIN, _sign("localhost"), SNOWMAN)
CHIMNEY = 10            # column of the cabin the smoke comes from

BUSHES = (("\\|/",), (" .--. ", "(____)"), ("\\\\|//",), (" .-. ", "(___)"),
          (".:.",))
DRIFTS = ("_.-._", ".--.", "~~", "..-''-..", "-", "~-", "__.", "'-._")

TRAIN = ("   oo  ___    ________   ________ ",
         "  _||_|[] |  | [] [] | | [] [] |",
         " /_______ |__|_______|_|_______|",
         " '(O)-(O)-'  '(O)-(O)'  '(O)-(O)'")
TRAIN_COLORS = {"[": 221, "]": 221, "O": 250, "(": 244, ")": 244, "-": 240}
TRAIN_SPEED = 10.0

CRESCENT = (" _ ", "( `", "(_,")
FULL_MOON = ("  .---.  ",
             " / o   \\ ",
             "|    .  |",
             "|  .  O |",
             " \\_____/ ")
BULBS = (196, 220, 39, 201, 46)
AURORA = (61, 60, 30, 36, 35, 42)  # from top to bottom


def _pine(height):
    """A fir with snow on every tier."""
    rows = []
    width = 1
    for index in range(height - 2):
        fresh = index % 3 == 0
        rows.append("/" + ("\"" if fresh else "^") * (2 * width - 1) + "\\")
        width += -1 if index % 3 == 2 and width > 1 else 1
    rows = ["^"] + rows + ["|"]
    half = max(len(row) for row in rows)
    return tuple(row.center(half) for row in rows)


def _warm(color):
    """The same color under a night light."""
    for limit, warm in ((250, 223), (244, 180), (238, 137), (232, 94)):
        if color >= limit:
            return warm
    return {117: 215, 153: 223, 110: 173, 23: 58, 7: 180}.get(color, color)


WARM = [_warm(color) for color in range(256)]


def _cells(sprite):
    """Yield (dx, dy, character) from the first to the last of each row."""
    for dy, row in enumerate(sprite):
        end = len(row.rstrip())
        for dx in range(len(row) - len(row.lstrip()), end):
            yield dx, dy, row[dx]


class Tux:
    """Decides what the penguin does: a script of (pose, seconds)."""

    def __init__(self):
        self.pose = "walk"
        self.left = random.uniform(4, 6)  # the first break comes early
        self.script = []
        self.speed = 0.0
        self.distance = 0.0
        self.age = 0.0        # seconds in the current pose
        self.command = None
        self.commands = []
        self.entered = True   # the command has been run
        self.can_slide = False

    def update(self, dt):
        """Advance; return the command at the moment Enter is pressed."""
        target = {"walk": WALK_SPEED, "slide": SLIDE_SPEED}.get(self.pose, 0)
        self.speed += (target - self.speed) * min(1.0, 2.0 * dt)
        if target == 0 and self.speed < 0.3:
            self.speed = 0.0
        self.distance += self.speed * dt
        self.age += dt
        self.left -= dt
        done = None
        if self.pose == "typing" and not self.entered:
            if self.left <= 0 or self.age >= self._enter_time():
                self.entered = True
                done = self.command
        if self.left <= 0:
            if not self.script:
                self._plan()
            self.pose, self.left = self.script.pop(0)
            self.age = 0.0
        return done

    def _enter_time(self):
        return 1.3 + len(self.command[0]) / KEYS_PER_SECOND

    def _plan(self):
        # The first break is for the laptop, and never two slides in a row.
        if self.can_slide and random.random() < SLIDE_CHANCE:
            self.can_slide = False
            self.script = [("slide", random.uniform(3, 5)), ("glide", 1.6),
                           ("stand", 0.8)]
        else:
            self.can_slide = True
            if not self.commands:
                self.commands = random.sample(COMMANDS, len(COMMANDS))
            self.command = self.commands.pop()
            self.entered = False
            typing = self._enter_time() + random.uniform(4, 5.5)
            self.script = [("stand", 1.4), ("sit", 0.6), ("reach", 0.8),
                           ("closed", 0.6), ("opening", 0.4),
                           ("typing", typing),
                           ("opening", 0.4), ("closed", 0.6),
                           ("reach", 0.7), ("sit", 0.5), ("stand", 0.7)]
        self.script.append(("walk", random.uniform(*WALK_TIME)))

    def typed(self):
        """Number of characters of the command on the screen."""
        return max(0, int((self.age - 0.8) * KEYS_PER_SECOND))

    def sprite(self, small):
        stepping = self.speed > 0.5 and int(self.distance / STRIDE) % 2
        if small:
            return {"typing": SMALL_TYPING, "opening": SMALL_CLOSED,
                    "closed": SMALL_CLOSED, "reach": SMALL_SIT,
                    "sit": SMALL_SIT}.get(
                        self.pose, SMALL_STEP if stepping else SMALL_STAND)
        if self.pose == "typing":
            busy = 0 < self.typed() < len(self.command[0])
            return TYPING[int(self.age * 5) % 2 if busy else 0]
        return {"slide": SLIDE, "glide": SLIDE, "sit": SIT, "reach": REACH,
                "closed": CLOSED, "opening": OPENING}.get(
                    self.pose, STEP if stepping else STAND)


class Effects:
    """What the commands started; each one fades in and out."""

    def __init__(self):
        self.left = {}
        self.levels = {}

    def start(self, name, seconds):
        self.left[name] = seconds
        self.left.pop(OPPOSITES.get(name), None)
        self.levels.setdefault(name, 0.0)

    def update(self, dt):
        for name in list(self.levels):
            self.left[name] = self.left.get(name, 0) - dt
            change = dt / FADE if self.left[name] > 0 else -dt / FADE
            self.levels[name] = min(1.0, self.levels[name] + change)
            if self.levels[name] <= 0 and self.left[name] <= 0:
                del self.levels[name], self.left[name]

    def level(self, name):
        """From 0, off, to 1, fully on."""
        return max(0.0, self.levels.get(name, 0.0))


class Flake:
    __slots__ = ("x", "y", "depth", "phase")

    def __init__(self, width, height):
        self.x = random.uniform(0, width)
        self.y = random.uniform(0, height)
        self.depth = random.random()  # 0 far, 1 near
        self.phase = random.uniform(0, math.tau)


class Style:
    description = "Tux in the snow: what he types on his laptop happens"
    fps = 12

    def __init__(self):
        self.seed = random.random()
        self.time = 0.0
        self.blink = 3.0
        self.tux = Tux()
        self.effects = Effects()
        self.prints = []    # (distance, time, character)
        self.meteors = []   # [x, y, seconds left]
        self.train = None   # position of the locomotive

    def resize(self, width, height):
        # Same seed: the landscape stays recognizable when resized.
        rng = random.Random(self.seed)
        self.width, self.height = width, height
        self.small = height < 16
        snow = max(2, height // 4)
        self.ground = ground = max(0, height - snow)  # first row of snow
        # Row Tux walks on: low enough to keep the laptop off the horizon.
        self.feet = min(height - 1, ground + max(3, snow // 2))
        self.left = max(0, int(width * 0.38) - 8)
        self.offsets = None
        self.meteors = []

        self.stars = [(rng.randrange(width), rng.randrange(ground),
                       rng.uniform(0, 20), rng.choice("......''+"))
                      for _ in range(width * ground // 40)] if ground else []
        self.moon = int(width * rng.uniform(0.7, 0.85))
        self.far_ridge = self._make_ridge(rng, max(2, int(ground * 0.62)))
        self.ridge = self._make_ridge(rng, max(2, int(ground * 0.42)))

        tallest = max(4, int(ground * 0.42))
        self.far_pines = self._scatter(
            rng, [_pine(size) for size in (3, 4) if size < ground // 2],
            (3, 4, 5, 6, 9))
        self.pines = self._scatter(
            rng, [_pine(size) for size in range(4, tallest + 1)
                  if size < ground - 2], (6, 8, 11, 15, 24))
        props = [prop for prop in PROPS if len(prop[0]) < ground - 1]
        turn = rng.randrange(len(PROPS))
        self.props = self._scatter(rng, props[turn:] + props[:turn],
                                   (30, 38, 48), True)
        room = height - 1 - self.feet
        self.bushes = self._scatter(
            rng, [bush for bush in BUSHES if len(bush) < room],
            (13, 21, 34, 45))
        self.texture = [self._make_snow(rng) for _ in range(snow)]

        self.usual = max(6, min(350, int(width * height * FLAKE_DENSITY)))
        self.flakes = [Flake(width, height) for _ in range(self.usual * 3)]

    def _make_ridge(self, rng, highest):
        """Endless mountain profile: (rows above the snow, character, snowy)."""
        ridge = []
        level = 0
        while len(ridge) < self.width + 60 or level:
            closing = len(ridge) >= self.width + 60
            if not closing:
                top = rng.randint(min(level + 1, highest), highest)
                for step in range(level, top):
                    ridge += [(step, "_", step >= top - 3),
                              (step, "/", step >= top - 3)]
                level = max(level, top)
            low = 0 if closing else rng.randint(0, level - 1)
            for step in range(level - 1, low - 1, -1):
                ridge += [(step, "\\", step >= level - 3),
                          (step, "_", step >= level - 3)]
            level = low
        return ridge

    def _scatter(self, rng, things, gaps, in_order=False):
        """Endless row of things: ([(position, thing)], length)."""
        placed = []
        x = 0
        while things and (x < self.width + 40
                          or in_order and len(placed) < len(things)):
            thing = things[len(placed) % len(things)] if in_order \
                else rng.choice(things)
            placed.append((x, thing))
            x += rng.choice(gaps)
        return placed, max(1, x)

    def _visible(self, scattered, shift):
        """Yield (x, thing) for what is on the screen."""
        placed, length = scattered
        for start, thing in placed:
            x = (start - shift) % length
            if x > length - 24:
                x -= length  # still leaving on the left
            if x < self.width:
                yield x, thing

    def _make_snow(self, rng):
        row = []
        while len(row) < self.width + 97:
            row += " " * rng.randint(1, 9)
            row += rng.choice(DRIFTS) if rng.random() < 0.4 \
                else rng.choice(".,'`.")
        return row

    # Time

    def update(self, dt):
        self.time += dt
        self.blink -= dt
        if self.blink < 0:
            self.blink = random.uniform(3, 7)

        before = self.tux.distance
        command = self.tux.update(dt)
        moved = self.tux.distance - before
        if command:
            self.effects.start(command[2], command[3])
            if command[2] == "train":
                self.train = float(self.width)
        self.effects.update(dt)

        self._update_prints(before)
        self._update_flakes(dt, moved)
        self._update_meteors(dt)
        if self.train is not None:
            self.train -= TRAIN_SPEED * dt + moved * 0.4
            if self.train < -len(TRAIN[-1]) - 25:
                self.train = None

    def _update_prints(self, before):
        if self.tux.pose in ("slide", "glide"):
            step, char = 1.0, "-"
        else:
            step, char = STRIDE, "\""
        if int(self.tux.distance / step) != int(before / step):
            self.prints.append((int(self.tux.distance), self.time, char))
        self.prints = [p for p in self.prints
                       if self.time - p[1] < PRINT_LIFE
                       and self.tux.distance - p[0] <= self.left + 8]

    def _update_flakes(self, dt, moved):
        wind = 0.5 + 9 * self.effects.level("wind")
        fall = 2.6 + 2 * self.effects.level("matrix")
        for flake in self.flakes:
            near = 0.3 + 0.7 * flake.depth
            flake.y += fall * near * dt
            flake.x -= moved * near * 0.8 + wind * near * dt
            flake.x += 0.5 * math.sin(self.time * 0.6 + flake.phase) * dt
            if flake.y >= self.height:
                flake.y %= self.height
                flake.x = random.uniform(0, self.width)
            flake.x %= self.width

    def _update_meteors(self, dt):
        for meteor in self.meteors:
            meteor[0] -= 20 * dt
            meteor[1] += 10 * dt
            meteor[2] -= dt
        self.meteors = [m for m in self.meteors if m[2] > 0]
        rate = 1 / 25 + 1.3 * self.effects.level("meteors")
        if random.random() < rate * dt:
            self.meteors.append([random.uniform(0.1, 1.1) * self.width,
                                 random.uniform(0, self.ground * 0.3),
                                 random.uniform(0.5, 1.0)])

    # Drawing, from the farthest to the nearest

    def draw(self, canvas):
        distance = self.tux.distance
        offsets = tuple(int(distance * pace)
                        for pace in (0.04, 0.08, 0.2, 0.35))
        if offsets != self.offsets:
            self.offsets = offsets
            self._paint_backdrop(*offsets)
        canvas.blit(self.backdrop)
        self._draw_sky(canvas)
        self._draw_bulbs(canvas)
        self._draw_snowfield(canvas)
        self._draw_train(canvas)
        self._draw_props(canvas)
        self._draw_flakes(canvas, False)
        self._draw_junior(canvas)
        self._draw_penguin(canvas, self.tux.sprite(self.small), self.left)
        self._draw_bushes(canvas)
        self._draw_flakes(canvas, True)
        self._draw_terminal(canvas)
        if self.effects.level("warm") > 0.5:
            for row in canvas.attrs:
                row[:] = [value & ~255 | WARM[value & 255] for value in row]

    def _paint_backdrop(self, farthest, far, wood, near):
        """Mountains and trees; redrawn only when they move."""
        self.backdrop = canvas = Canvas(self.width, self.height)
        self.skyline = [self.ground] * self.width
        self.bulbs = {}
        self._paint_ridge(canvas, self.far_ridge, farthest, 239, 236, None)
        self._paint_ridge(canvas, self.ridge, far, 254, 243, 238)
        for x, pine in self._visible(self.far_pines, wood):
            self._paint_pine(canvas, x, pine, True)
        for x, pine in self._visible(self.pines, near):
            self._paint_pine(canvas, x, pine, False)

    def _paint_ridge(self, canvas, ridge, shift, snow, rock, shade):
        for x in range(self.width):
            column = (x + shift) % len(ridge)
            level, char, snowy = ridge[column]
            top = self.ground - 1 - level
            self.skyline[x] = min(self.skyline[x], top)
            canvas.put(x, top, char, snow if snowy else rock)
            falling = char == "\\" or (
                char == "_" and ridge[column - 1][1] == "\\")
            for y in range(top + 1, self.ground):
                if shade is None:
                    fill = " "
                elif falling and y - top < 5:  # the side in the shade
                    fill = ":" if (column + y) % 2 else "."
                else:
                    fill = "." if (column * 7 + y * 5) % 11 == 0 else " "
                canvas.put(x, y, fill, shade or rock)

    def _paint_pine(self, canvas, left, pine, far):
        top = self.ground - len(pine)
        for dx, dy, char in _cells(pine):
            x, y = left + dx, top + dy
            if far:
                color = 240 if char == "\"" or dy == 0 else 22
            else:
                color = {"\"": 253, "|": 94, "^": 23}.get(char, 29)
                if dy == 0:
                    color = 255
            canvas.put(x, y, char, color)
            self.bulbs.pop((x, y), None)
            if not far and char == "^" and dy and (dx + dy * 2) % 3 == 0:
                self.bulbs[x, y] = dx + dy * 3
            if 0 <= x < self.width:
                self.skyline[x] = min(self.skyline[x], y)

    def _draw_sky(self, canvas):
        for x, y, phase, char in self.stars:
            if y < self.skyline[x]:
                dim = (self.time + phase) % 20 < 1.5
                canvas.put(x, y, char, 238 if dim else 246)
        self._draw_aurora(canvas, self.effects.level("aurora"))
        if self.width >= 30 and self.ground >= 8:
            full = self.effects.level("moon") > 0.5
            moon = FULL_MOON if full else CRESCENT
            for dx, dy, char in _cells(moon):
                self._put_sky(canvas, self.moon - 3 * full + dx, 1 + dy, char,
                              230, full)
        for x, y, _ in self.meteors:
            x, y = int(x), int(y)
            self._put_sky(canvas, x, y, "*", 231, True)
            for step in range(1, 7):
                self._put_sky(canvas, x + step, y - (step + 1) // 2,
                              "." if step % 2 else "'", 254 - step * 2)

    def _put_sky(self, canvas, x, y, char, color, bold=False):
        if 0 <= x < self.width and y < self.skyline[x]:
            canvas.put(x, y, char, color, bold)

    def _draw_aurora(self, canvas, level):
        if not level:
            return
        time = self.time
        for x in range(self.width):
            glow = (math.sin(x * 0.07 + time * 0.16)
                    + math.sin(x * 0.029 - time * 0.1) + 1.7) / 3.7
            length = int(glow * level * self.ground * 0.6)
            top = 1 + int(1.5 + 1.5 * math.sin(x * 0.05 + time * 0.12))
            for step in range(length):
                color = AURORA[step * len(AURORA) // length]
                char = ":" if step * 2 > length else "."
                if (x + step) % 3 == 0:
                    char = "|" if step * 2 > length else ":"
                self._put_sky(canvas, x, top + step, char, color)

    def _draw_bulbs(self, canvas):
        level = self.effects.level("lights")
        if not level:
            return
        for (x, y), key in self.bulbs.items():
            if key % 7 < level * 7:
                lit = int(self.time * 0.8 + key * 0.37) % 3
                canvas.put(x, y, "o" if lit else ".",
                           BULBS[key % len(BULBS)], bool(lit))

    def _draw_snowfield(self, canvas):
        bright = 255 if self.effects.level("moon") > 0.5 else 248
        for row, texture in enumerate(self.texture):
            y = self.ground + row
            # Closer rows scroll faster; the one under Tux exactly like him.
            pace = 0.5 + 0.5 * row / max(1, self.feet - self.ground)
            shift = int(self.tux.distance * pace)
            for x in range(self.width):
                char = texture[(x + shift) % len(texture)]
                if row == 0 and char == " ":
                    char = "_"
                if char != " ":
                    canvas.put(x, y, char, bright if row else 254)
        for place, born, char in self.prints:
            x = self.left + 5 + place - int(self.tux.distance)
            age = (self.time - born) / PRINT_LIFE
            canvas.put(x, self.feet, char, 250 - int(age * 12))

    def _draw_train(self, canvas):
        if self.train is None:
            return
        left = int(self.train)
        top = self.ground - len(TRAIN) + 1
        for dx, dy, char in _cells(TRAIN):
            color = TRAIN_COLORS.get(char, 167 if dx < 11 else 67)
            canvas.put(left + dx, top + dy, char, color, char in "[]")
        for puff in range(7):
            drift = (self.time * 1.5 + puff) % 7
            canvas.put(left + 3 + int(drift * 3.5), top - 1 - int(drift / 2.5),
                       "Oo."[2 if drift > 5 else 1 if drift > 2 else 0],
                       252 - int(drift * 2))

    def _draw_props(self, canvas):
        shift = int(self.tux.distance * 0.5)
        for left, (sprite, colors, default) in self._visible(self.props, shift):
            top = self.ground - len(sprite) + 1
            for dx, dy, char in _cells(sprite):
                canvas.put(left + dx, top + dy, char,
                           colors.get(char, default), char in "#O")
            if sprite is CABIN[0]:
                for puff in range(4):
                    rise = (self.time * 0.6 + puff) % 4
                    sway = int(1.5 * math.sin(rise * 1.3 + self.time * 0.2))
                    canvas.put(left + CHIMNEY + sway + int(rise / 2),
                               top - 1 - int(rise), "(" if puff % 2 else ")",
                               248 - int(rise * 2.5))

    def _draw_bushes(self, canvas):
        shift = int(self.tux.distance * 1.3)
        for left, sprite in self._visible(self.bushes, shift):
            top = self.height - len(sprite)
            for dx, dy, char in _cells(sprite):
                canvas.put(left + dx, top + dy, char,
                           101 if char in "\\|/" else 245)

    def _draw_flakes(self, canvas, near):
        amount = 1 + 2 * self.effects.level("snow")
        amount *= 1 - 0.95 * self.effects.level("calm")
        matrix = self.effects.level("matrix")
        for index, flake in enumerate(self.flakes[:int(self.usual * amount)]):
            if (flake.depth > 0.75) != near:
                continue
            x, y = int(flake.x), int(flake.y)
            if index % 10 < matrix * 10:
                char = "01"[(index + int(self.time * 2)) % 2]
                canvas.put(x, y, char, 46 if near else 34, near)
                canvas.put(x, y - 1, "10"[index % 2], 28)
            elif near:
                canvas.put(x, y, "*", 255)
            elif flake.depth > 0.35:
                canvas.put(x, y, "+", 250)
            else:
                canvas.put(x, y, ".", 244)

    def _draw_junior(self, canvas):
        """The clone waddles in from the left, and later stays behind."""
        level = self.effects.level("junior")
        if not level:
            return
        target = self.left - 8
        x = int(-7 + (target + 7) * level)
        waddling = level < 1 or self.tux.speed > 0.5
        if waddling:
            sprite = (SMALL_STEP, SMALL_STAND)[int(self.time * 2.5) % 2]
        else:
            sprite = SMALL_SIT if self.tux.pose == "typing" else SMALL_STAND
        self._draw_penguin(canvas, sprite, x)

    def _draw_penguin(self, canvas, sprite, left):
        top = self.feet - len(sprite) + 1
        for dy, row in enumerate(sprite):
            canvas.put(left + len(row) - len(row.lstrip()) - 1, top + dy, " ")
            canvas.put(left + len(row.rstrip()), top + dy, " ")
        for dx, dy, char in _cells(sprite):
            if char == "o" and self.blink < 0.2:
                char = "-"
            color, bold = TUX_COLORS.get(char, (7, False))
            canvas.put(left + dx, top + dy, char, color, bold)

    def _draw_terminal(self, canvas):
        """The window of the laptop, floating next to it."""
        tux = self.tux
        if tux.pose != "typing" or tux.age < 0.4:
            return
        command, answer = tux.command[:2]
        line = "$ " + command[:tux.typed()]
        if not tux.entered:
            answer = ""
            if int(self.time * 2) % 2 == 0:
                line += "_"
        inside = max(len(command) + 3, len(tux.command[1]), 18)
        x = self.left + (11 if self.small else 18)
        y = self.feet - (6 if self.small else 9)
        room = self.width - inside - 4
        if x > room:  # narrow terminal: move above the head
            x = max(0, room)
            y -= 1 if self.small else 3
        y = max(0, y)
        title = ".-[ tux@snow ]"
        canvas.text(x, y, title + "-" * (inside + 3 - len(title)) + ".", 244)
        for row, (text, color) in enumerate(((line, 114), (answer, 252)), 1):
            canvas.text(x, y + row, "| " + " " * inside + " |", 244)
            canvas.text(x + 2, y + row, text, color)
        canvas.text(x, y + 3, "'" + "-" * (inside + 2) + "'", 244)
