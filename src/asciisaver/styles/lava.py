"""Lava lamp: blobs that rise, merge and split.

Each blob generates a field that vanishes at a finite distance. The fields
add up: where the total exceeds a threshold there is lava, so two nearby
blobs join on their own. Distances are in screen heights.
"""

import math
import random

CELL_RATIO = 0.5       # width of a cell relative to its height
REACH = 1.9            # field radius relative to the blob radius
POOL = 0.13            # thickness of the lava field at the bottom and top

# (threshold, character, color, bold), from the edge to the center
LEVELS = (
    (0.50, ".", 88, False),
    (0.56, ":", 124, False),
    (0.64, "=", 160, False),
    (0.74, "+", 202, False),
    (0.88, "*", 208, False),
    (1.02, "#", 214, True),
    (1.16, "@", 226, True),
)
STEPS = 40             # resolution of the field -> look table
TABLE = []
for _step in range(int(LEVELS[-1][0] * STEPS) + 2):
    _look = None
    for _level in LEVELS:
        if _step / STEPS >= _level[0]:
            _look = _level[1:]
    TABLE.append(_look)


class Blob:
    def __init__(self):
        self.across = random.uniform(0.08, 0.92)  # fraction of the width
        self.y = random.uniform(0.1, 1.0)         # 0 at the top, 1 at the bottom
        self.speed = 0.0
        self.heat = random.random()
        self.radius = random.uniform(0.075, 0.15)
        self.phase = random.uniform(0, math.tau)
        self.sway = random.uniform(0.15, 0.4)
        self.rate = random.uniform(0.06, 0.16)    # how quickly it exchanges heat
        self.lift = random.uniform(0.12, 0.26)    # how fast it moves

    def update(self, dt):
        # Heats up only at the bottom and cools down only at the top: halfway
        # it keeps its heat, so it goes on rising and sinking.
        if self.y > 0.85:
            self.heat = min(1.0, self.heat + self.rate * dt)
        elif self.y < 0.18:
            self.heat = max(0.0, self.heat - self.rate * dt)
        push = (0.5 - self.heat) * self.lift
        self.speed += (push - self.speed * 1.2) * dt
        self.y += self.speed * dt
        if not -0.02 <= self.y <= 1.02:
            self.y = min(1.02, max(-0.02, self.y))
            self.speed = 0.0
        self.phase += self.sway * dt


class Style:
    description = "lava blobs that rise, merge and split"
    fps = 15

    def __init__(self):
        self.blobs = []

    def resize(self, width, height):
        self.width, self.height = width, height
        self.span = width * CELL_RATIO / height  # width in heights
        count = max(3, min(26, round(self.span * 6)))
        del self.blobs[count:]
        while len(self.blobs) < count:
            self.blobs.append(Blob())

    def update(self, dt):
        for blob in self.blobs:
            blob.update(dt)

    def _field(self):
        width, height = self.width, self.height
        rows = []
        for y in range(height):
            level = (y + 0.5) / height
            floor = max(0.0, 1 - (1 - level) / POOL)
            ceiling = max(0.0, 1 - level / (POOL * 0.6))
            rows.append([1.1 * floor + 0.8 * ceiling] * width)

        for blob in self.blobs:
            reach = blob.radius * REACH
            center = blob.across * self.span + 0.05 * math.sin(blob.phase)
            left = max(0, int((center - reach) * height / CELL_RATIO))
            right = min(width, int((center + reach) * height / CELL_RATIO) + 2)
            top = max(0, int((blob.y - reach) * height))
            bottom = min(height, int((blob.y + reach) * height) + 2)
            across = [(((x + 0.5) * CELL_RATIO / height - center) / reach) ** 2
                      for x in range(left, right)]
            for y in range(top, bottom):
                rest = 1 - (((y + 0.5) / height - blob.y) / reach) ** 2
                if rest <= 0:
                    continue
                row = rows[y]
                for x, distance in enumerate(across, left):
                    value = rest - distance
                    if value > 0:
                        row[x] += 1.2 * value * value
        return rows

    def draw(self, canvas):
        last = len(TABLE) - 1
        lowest = LEVELS[0][0]
        for y, row in enumerate(self._field()):
            for x, value in enumerate(row):
                if value >= lowest:
                    look = TABLE[min(last, int(value * STEPS))]
                    if look:
                        canvas.put(x, y, look[0], look[1], look[2])
