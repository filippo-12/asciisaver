"""Approaching star field."""

import random

DENSITY = 1 / 22      # stars per cell
NEAREST = 0.04        # distance at which a star leaves the scene
TINTS = (None, None, None, None, None, 153, 117, 223, 216)

# (maximum distance, character, gray, bold), nearest first
LOOKS = (
    (0.14, "@", 231, True),
    (0.26, "O", 255, True),
    (0.42, "o", 252, False),
    (0.60, "+", 247, False),
    (0.80, ".", 243, False),
    (9.00, ".", 239, False),
)


class Star:
    __slots__ = ("x", "y", "z", "tint")

    def __init__(self, z):
        self.x = random.uniform(-1, 1)
        self.y = random.uniform(-1, 1)
        self.z = z
        self.tint = random.choice(TINTS)


class Style:
    description = "approaching star field, with depth"
    fps = 24

    def __init__(self):
        self.stars = []
        self.width = self.height = 0

    def resize(self, width, height):
        self.width, self.height = width, height
        count = max(12, min(700, int(width * height * DENSITY)))
        del self.stars[count:]
        while len(self.stars) < count:
            self.stars.append(Star(random.uniform(NEAREST, 1)))

    def update(self, dt):
        for index, star in enumerate(self.stars):
            star.z -= 0.16 * dt
            if (star.z < NEAREST or abs(star.x) > star.z * 1.1
                    or abs(star.y) > star.z * 1.1):
                self.stars[index] = Star(random.uniform(0.85, 1))

    def _project(self, star, z):
        x = (star.x / z + 1) * self.width / 2
        y = (star.y / z + 1) * self.height / 2
        return int(x // 1), int(y // 1)

    def draw(self, canvas):
        # Farthest to nearest, so that closer stars cover the others.
        for star in sorted(self.stars, key=lambda s: -s.z):
            for limit, char, color, bold in LOOKS:
                if star.z <= limit:
                    break
            x, y = self._project(star, star.z)
            if star.z < 0.42:
                # Short trail, where the star was a moment ago.
                tail = self._project(star, star.z + 0.012)
                if tail != (x, y):
                    canvas.put(tail[0], tail[1], ".", 240)
            if star.tint and star.z < 0.6:
                color = star.tint
            canvas.put(x, y, char, color, bold)
