"""Styles: every module in this folder that defines a Style class.

Style interface:
    description         one line, shown by --help
    fps                 optional, frames per second (default 20)
    resize(w, h)        called before anything else and on every size change
    update(dt)          advance by dt seconds (already scaled by --speed)
    draw(canvas)        draw on an empty canvas (see canvas.py)

Files whose name starts with "_" are ignored.
"""

import importlib
import pkgutil


def names():
    return sorted(m.name for m in pkgutil.iter_modules(__path__)
                  if not m.name.startswith("_"))


def load(name):
    """Return the Style class of the given module."""
    return importlib.import_module("%s.%s" % (__name__, name)).Style
