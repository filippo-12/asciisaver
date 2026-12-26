"""Night skyline with windows, traffic and a passing UFO."""

import random

from ..canvas import Canvas

WALL = 240
FAR = 237
DARK_WINDOW = 238
LIT_WINDOWS = (228, 228, 222, 223, 186, 117)
WINDOW_PERIOD = 45.0      # mean seconds between changes of one window
CAR_COLORS = (203, 75, 114, 179, 250, 176, 81)

# Sprites facing right and left, from top to bottom.
TALL_CARS = (
    ((".-'--`-._ ", "'-O---O--'"), (" _.-'--`-.", "'--O---O-'")),
    ((" ________ ", "|[][][]| \\", "'-O----O-'"),
     (" ________ ", "/ |[][][]|", "'-O----O-'")),
)
SHORT_CARS = ((("[o==o)",), ("(o==o]",)), (("[o===o]>",), ("<[o===o]",)))

UFO = ("   _.-._   ",
       " _/_____\\_ ",
       "(_________)")
UFO_WIDTH = len(UFO[0])


class Car:
    def __init__(self, sprites, direction):
        self.rows = random.choice(sprites)[0 if direction > 0 else 1]
        self.length = max(len(row) for row in self.rows)
        self.color = random.choice(CAR_COLORS)
        self.speed = random.uniform(9, 20)
        self.travelled = -float(self.length)  # position of the rear end


class Lane:
    """One-way lane; cars never overtake or overlap."""

    def __init__(self, bottom, direction, sprites):
        self.bottom = bottom
        self.direction = direction
        self.sprites = sprites
        self.cars = []  # the first one is the furthest ahead
        self.wait = random.uniform(0, 3)

    def update(self, dt, width):
        ahead = None
        for car in self.cars:
            car.travelled += car.speed * dt
            if ahead:
                limit = ahead.travelled - car.length - 3
                car.travelled = min(car.travelled, limit)
            ahead = car
        self.cars = [car for car in self.cars if car.travelled < width]
        self.wait -= dt
        if self.wait <= 0 and (not self.cars or self.cars[-1].travelled > 4):
            self.cars.append(Car(self.sprites, self.direction))
            self.wait = random.expovariate(1 / 4.0) + 0.5

    def draw(self, canvas):
        for car in self.cars:
            x = int(car.travelled // 1)
            if self.direction < 0:
                x = canvas.width - x - car.length
            top = self.bottom - len(car.rows) + 1
            for dy, row in enumerate(car.rows):
                for dx, char in enumerate(row):
                    if char != " ":
                        canvas.put(x + dx, top + dy, char, car.color)
            front, rear = x + car.length - 1, x
            if self.direction < 0:
                front, rear = rear, front
            canvas.put(front, self.bottom, "*", 229, True)
            canvas.put(rear, self.bottom, "*", 160)


class Ufo:
    """Crosses the sky, stops once and turns on its beam."""

    def __init__(self, width):
        self.direction = random.choice((-1, 1))
        self.x = float(-UFO_WIDTH if self.direction > 0 else width)
        self.y = random.randint(0, 1)
        self.stop = random.uniform(0.2, 0.7) * width
        self.hover = random.uniform(3, 5)
        self.age = 0.0
        self.beaming = False

    def update(self, dt):
        self.age += dt
        arrived = (self.x - self.stop) * self.direction >= 0
        self.beaming = arrived and self.hover > 0
        if self.beaming:
            self.hover -= dt
        else:
            self.x += 16 * self.direction * dt

    def gone(self, width):
        return self.x > width if self.direction > 0 else self.x < -UFO_WIDTH

    def draw(self, canvas, skyline):
        left = int(self.x // 1)
        if self.beaming:
            self._draw_beam(canvas, left + UFO_WIDTH // 2, skyline)
        for dy, row in enumerate(UFO):
            start = len(row) - len(row.lstrip())
            for dx in range(start, len(row.rstrip())):
                canvas.put(left + dx, self.y + dy, row[dx], 121, dy == 0)
        phase = int(self.age * 5)
        for lamp in range(4):
            color = 213 if (lamp + phase) % 2 else 227
            canvas.put(left + 2 + lamp * 2, self.y + 2, "o", color, True)

    def _draw_beam(self, canvas, center, skyline):
        top = self.y + len(UFO)
        shift = int(self.age * 8)
        for y in range(top, canvas.height):
            half = 1 + (y - top) // 3
            for x in range(center - half, center + half + 1):
                if 0 <= x < canvas.width and y < skyline[x]:
                    char = ":" if (x + y + shift) % 2 else "."
                    canvas.put(x, y, char, 157)


class Style:
    description = "night skyline with windows, cars and the odd UFO"
    fps = 15

    def __init__(self):
        self.seed = random.random()
        self.time = 0.0
        self.ufo = None
        self.ufo_wait = random.uniform(8, 20)

    def resize(self, width, height):
        # Same seed: the city stays recognizable when resized.
        self.rng = random.Random(self.seed)
        self.width, self.height = width, height
        self.backdrop = Canvas(width, height)
        self.ufo = None

        if height >= 20:
            road, sprites = 6, TALL_CARS
        elif height >= 8:
            road, sprites = 4, SHORT_CARS
        else:
            road, sprites = 2, SHORT_CARS
        self.ground = max(0, height - road)  # sidewalk row
        if road == 2:
            self.lanes = [Lane(height - 1, 1, sprites)]
        else:
            self.lanes = [Lane(self.ground + road // 2 - 1, -1, sprites),
                          Lane(height - 1, 1, sprites)]
        self.skyline = [self.ground] * width
        self.windows = []   # [x, y, lit]
        self.beacons = []

        self._build_sky()
        self._build_far()
        self._build_near()
        self._build_road(road)

    def _build_sky(self):
        area = self.width * self.ground
        self.stars = [(self.rng.randrange(self.width),
                       self.rng.randrange(self.ground),
                       self.rng.uniform(0, 20))
                      for _ in range(area // 45)]
        if self.width >= 40 and self.ground >= 14:
            x = int(self.width * self.rng.uniform(0.1, 0.85))
            for dy, row in enumerate((" _ ", "( `", "(_,")):
                self.backdrop.text(x, 1 + dy, row, 230)
            self.stars = [s for s in self.stars
                          if not (x <= s[0] < x + 3 and s[1] < 4)]

    def _build_far(self):
        """Distant silhouettes, visible between the buildings."""
        x = 0
        while x < self.width:
            width = self.rng.randint(5, 12)
            top = self.ground - int(self.ground * self.rng.uniform(0.35, 0.72))
            for column in range(x, min(x + width, self.width)):
                self.skyline[column] = top
                for y in range(top, self.ground):
                    self.backdrop.put(column, y, ":", FAR)
            x += width

    def _build_near(self):
        x = -self.rng.randint(0, 4)
        while x < self.width and self.ground >= 3:
            width = 3 * self.rng.randint(3, 6) + 2
            tall = max(2, int(self.ground * self.rng.uniform(0.22, 0.64)))
            self._building(x, self.ground - tall, width)
            x += width + self.rng.choice((0, 0, 1, 2, 4))

    def _building(self, left, top, width):
        put = self.backdrop.put
        right = left + width - 1
        for x in range(left, right + 1):
            put(x, top, "_" if left < x < right else " ", WALL)
            for y in range(top + 1, self.ground):
                put(x, y, "|" if x in (left, right) else " ", WALL)
            if 0 <= x < self.width:
                self.skyline[x] = min(self.skyline[x], top)
        if self.rng.random() < 0.35 and top >= 6:
            mast = left + width // 2
            for y in range(top - 2, top):
                put(mast, y, "|", WALL)
            self.beacons.append((mast, top - 3, self.rng.uniform(0, 2)))
        busy = self.rng.uniform(0.25, 0.65)
        for y in range(top + 2, self.ground - 1, 2):
            for x in range(left + 2, right - 1, 3):
                if x + 1 < 0 or x >= self.width:
                    continue
                window = [x, y, self.rng.random() < busy]
                self.windows.append(window)
                self._paint(window)

    def _paint(self, window):
        x, y, lit = window
        if lit:
            self.backdrop.text(x, y, "##", random.choice(LIT_WINDOWS))
        else:
            self.backdrop.text(x, y, "..", DARK_WINDOW)

    def _build_road(self, road):
        for y in range(self.ground, self.height):
            self.backdrop.text(0, y, " " * self.width)
        self.backdrop.text(0, self.ground, "=" * self.width, 244)
        if road > 2:
            middle = self.ground + road // 2
            for x in range(self.width):
                if x % 8 < 4:
                    self.backdrop.put(x, middle, "-", 178)

    def update(self, dt):
        self.time += dt
        for window in self.windows:
            if random.random() < dt / WINDOW_PERIOD:
                window[2] = not window[2]
                self._paint(window)
        for lane in self.lanes:
            lane.update(dt, self.width)
        if self.ufo:
            self.ufo.update(dt)
            if self.ufo.gone(self.width):
                self.ufo = None
                self.ufo_wait = random.uniform(25, 60)
        elif self.width >= 30 and self.ground >= 12:
            self.ufo_wait -= dt
            if self.ufo_wait <= 0:
                self.ufo = Ufo(self.width)

    def draw(self, canvas):
        canvas.blit(self.backdrop)
        for x, y, phase in self.stars:
            if y < self.skyline[x]:
                dim = (self.time + phase) % 20 < 1.5
                canvas.put(x, y, ".", 238 if dim else 248)
        for x, y, phase in self.beacons:
            if (self.time + phase) % 2 < 1:
                canvas.put(x, y, "*", 196, True)
        if self.ufo:
            self.ufo.draw(canvas, self.skyline)
        for lane in self.lanes:
            lane.draw(canvas)
