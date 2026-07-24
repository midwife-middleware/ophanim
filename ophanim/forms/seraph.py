"""Six wings, and the wings are also full of eyes.

    "Each one had six wings; with twain he covered his face, and with twain he
     covered his feet, and with twain he did fly."          — Isaiah 6:2

    "Their whole body, and their backs, and their hands, and their wings ...
     were full of eyes round about."                        — Ezekiel 10:12
"""

from __future__ import annotations

import math

from ..core import mul, rot_x, rot_y, xform
from . import register

SHOULDER = 1.30
TIERS = (
    # y_shoulder, angle_hi, angle_lo, length, curl, flap phase
    (0.30, 1.18, 0.44, 1.55, +0.44, 0.0),  # with twain he covered his face
    (0.00, 0.26, -0.26, 1.80, -0.06, 2.1),  # with twain he did fly
    (-0.30, -0.42, -1.14, 1.45, -0.42, 4.2),  # with twain he covered his feet
)
FEATHERS = 7
SAMPLES = 30
EYE_EVERY = 6


def wings(scene, idx0=0, scale=1.0, origin=(0.0, 0.0, 0.0), shoulder=SHOULDER, tiers=TIERS):
    """Three pairs of pinions, each pinion a fan of feathers set with eyes."""
    t, gl = scene.t, scene.gl
    ox, oy, oz = origin
    body = mul(rot_y(0.26 * math.sin(t * 0.31)), rot_x(0.06 * math.sin(t * 0.47)))
    idx = idx0
    for y0, a_hi, a_lo, length, curl, phase in tiers:
        flap = 0.17 * math.sin(t * 0.9 + phase)
        for side in (-1.0, 1.0):
            for fi in range(FEATHERS):
                frac = fi / (FEATHERS - 1)
                ang = a_lo + (a_hi - a_lo) * frac
                span = length * (0.70 + 0.32 * math.sin(math.pi * frac))
                for si in range(SAMPLES):
                    u = si / (SAMPLES - 1)
                    aeff = ang + curl * u * u * 0.8 + flap * u
                    r = 0.12 + u * span
                    # Each successive pinion lies further back, so the depth
                    # ramp alone renders the fan as a fan.
                    local = (
                        side * (shoulder + r * math.cos(aeff)) * scale,
                        (y0 + r * math.sin(aeff)) * scale,
                        (-0.30 - 0.80 * frac - 0.45 * math.sin(u * math.pi * 0.8)) * scale,
                    )
                    x, y, z = xform(body, local)
                    p = (x + ox, y + oy, z + oz)

                    idx += 1
                    if si % EYE_EVERY == 3 and u > 0.18:
                        scene.eye(p, idx, scene.pal.wing, bias=-0.35, boost=0.06)
                    else:
                        scene.dot(p, gl.wing, scene.pal.wing, bias=-0.35, k=0.9)
    return idx


def core_of_eyes(scene, idx0=0, radius=0.34, count=90, origin=(0.0, 0.0, 0.0)):
    """What the wings are wrapped around. Best not to look directly at it."""
    ox, oy, oz = origin
    t = scene.t
    idx = idx0
    for i in range(count):
        # Fibonacci sphere — an even scattering with no seams to catch the eye.
        phi = math.acos(1.0 - 2.0 * (i + 0.5) / count)
        theta = math.pi * (1.0 + 5.0 ** 0.5) * (i + 0.5) + t * 0.4
        p = (
            ox + radius * math.sin(phi) * math.cos(theta),
            oy + radius * math.cos(phi),
            oz + radius * math.sin(phi) * math.sin(theta),
        )
        idx += 1
        scene.eye(p, idx, scene.pal.eye, boost=0.1)
    return idx


def draw(scene, idx0=0):
    idx = wings(scene, idx0, shoulder=0.46)
    return core_of_eyes(scene, idx)


register("seraph", "six wings, and the wings full of eyes (Isaiah 6:2)", draw,
         ext=(2.35, 1.55), fit=0.70)
