"""More than one.

    "And they went every one straight forward: whither the spirit was to go,
     they went; and they turned not when they went."        — Ezekiel 1:12

A field of wheels receding into the dark, drifting on the same errand.  There
is no focal point on purpose.
"""

from __future__ import annotations

import math

from ..core import hashf
from . import register
from .ophan import wheels

COUNT = 9

# Smaller wheels, fewer rings each — a host has to stay cheap.
LEAN = (
    (0.42, 0.30, +0.62, 0.23),
    (0.80, -0.45, -0.40, 0.31),
)


def draw(scene, idx0=0):
    t = scene.t
    idx = idx0
    order = []
    for i in range(COUNT):
        # Deterministic scatter — the same host every time you look.
        ax, ay, az = hashf(i * 5 + 1), hashf(i * 5 + 2), hashf(i * 5 + 3)
        depth = -1.5 + 3.4 * az
        drift = math.sin(t * (0.18 + 0.12 * ax) + i * 2.2)
        origin = (
            (ax - 0.5) * 5.2 + drift * 0.35,
            (ay - 0.5) * 2.9 + math.sin(t * 0.23 + i) * 0.14,
            depth,
        )
        order.append((depth, i, origin, 0.34 + 0.30 * ay))
    # Far ones first so the z-buffer has less to argue about.
    order.sort()
    for _, i, origin, scale in order:
        idx = wheels(scene, idx, scale=scale, origin=origin,
                     spin=0.6 + 1.1 * hashf(i * 5 + 4), rings=LEAN)
    return idx


register("host", "whither the spirit was to go, they went (Ezekiel 1:12)", draw,
         ext=(3.10, 1.80), fit=0.86)
