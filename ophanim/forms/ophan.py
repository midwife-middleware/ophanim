"""The wheels.

    "The appearance of the wheels and their work was like unto the colour of a
     beryl ... their appearance and their work was as it were a wheel in the
     middle of a wheel.  As for their rings, they were so high that they were
     dreadful; and their rings were full of eyes round about them four."
                                                          — Ezekiel 1:16-18
"""

from __future__ import annotations

import math

from ..core import mul, rot_x, rot_y, rot_z, xform
from . import register

WHEELS = (
    # radius, tilt,  spin,   wobble
    (0.48, 0.30, +0.62, 0.23),
    (0.86, -0.45, -0.40, 0.31),
    (1.24, 0.55, +0.24, 0.17),
    (1.62, -0.22, -0.15, 0.41),
)
EYE_EVERY = 4  # one eye per four rim samples


def wheels(scene, idx0=0, scale=1.0, origin=(0.0, 0.0, 0.0), spin=1.0, rings=WHEELS):
    """Nested pairs of perpendicular rings, rims beaded with eyes."""
    cam, gl, t = scene.cam, scene.gl, scene.t
    ox, oy, oz = origin
    idx = idx0
    for wi, (radius, tilt, sp, wob) in enumerate(rings):
        radius *= scale
        M = mul(
            rot_y(t * sp * spin * 1.7 + wi),
            mul(rot_x(tilt + 0.34 * math.sin(t * wob)), rot_z(0.21 * math.cos(t * wob * 1.3))),
        )
        # Sample the rim finely enough to draw an unbroken circle, then set an
        # eye every EYE_EVERY samples: rings full of eyes round about.
        n = max(48, int(2.0 * math.pi * radius * cam.K / cam.dist / 0.55))
        for plane in (0, 1):
            for i in range(n):
                a = 2.0 * math.pi * i / n + (0.0 if plane == 0 else math.pi / n)
                ca, sa = math.cos(a), math.sin(a)
                local = (radius * ca, radius * sa, 0.0) if plane == 0 else (radius * ca, 0.0, radius * sa)
                x, y, z = xform(M, local)
                p = (x + ox, y + oy, z + oz)

                if i % EYE_EVERY != plane * 2:
                    # bare rim — it loses ties to the eye it carries
                    scene.dot(p, gl.rim, scene.pal.wheel, bias=-0.002, k=0.85)
                else:
                    idx += 1
                    scene.eye(p, idx, scene.pal.wheel)
    return idx


def draw(scene, idx0=0):
    return wheels(scene, idx0)


register("ophan", "a wheel in the middle of a wheel (Ezekiel 1:16)", draw,
         ext=(1.75, 1.75), fit=0.82)
