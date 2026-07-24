"""The bestiary.

A form is a function that draws one apparition into a :class:`~ophanim.core.Scene`.
To add one: write a module here, call :func:`register` at import time, and add it
to ``_MODULES`` below.  That is the whole extension mechanism.

    from . import register

    def draw(scene, idx0=0):
        scene.eye((0.0, 0.0, 0.0), idx0)

    register("mote", "a single eye, unbothered", draw, ext=(1.0, 1.0))
"""

from __future__ import annotations


class Form:
    __slots__ = ("name", "note", "ext_x", "ext_y", "fit", "cy", "draw")

    def __init__(self, name, note, draw, ext=(1.75, 1.75), fit=1.0, cy=0.0):
        self.name = name
        self.note = note
        self.ext_x, self.ext_y = ext
        self.fit = fit      # tuned by looking at it; see Camera.__init__
        self.cy = cy        # world y that should land in the middle of the screen
        self.draw = draw


REGISTRY = {}
ORDER = []


def register(name, note, draw, **kw):
    REGISTRY[name] = Form(name, note, draw, **kw)
    if name not in ORDER:
        ORDER.append(name)
    return draw


_MODULES = ("ophan", "seraph", "cherub", "merkabah", "host")

for _m in _MODULES:
    __import__(__name__ + "." + _m)
del _m


def get(name):
    try:
        return REGISTRY[name]
    except KeyError:
        raise SystemExit(
            "unknown form %r — try one of: %s" % (name, ", ".join(ORDER))
        )


def cycle(name, step=1):
    i = (ORDER.index(name) + step) % len(ORDER)
    return ORDER[i]
