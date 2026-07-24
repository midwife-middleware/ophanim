"""The whole vision, assembled.

    "And the likeness of the firmament upon the heads of the living creature
     was as the colour of the terrible crystal, stretched forth over their
     heads above ... and above the firmament that was over their heads was the
     likeness of a throne, as the appearance of a sapphire stone ...

     As the appearance of the bow that is in the cloud in the day of rain, so
     was the appearance of the brightness round about.  This was the
     appearance of the likeness of the glory of the LORD."
                                                          — Ezekiel 1:22-28

Note the hedging in that last line: *the appearance of the likeness of the
glory*.  Three removes.  So the throne is drawn as a brightness and not as a
figure — putting a little man up there would be presumptuous and would also
look bad.
"""

from __future__ import annotations

import math

from ..core import clamp01, hashf, hsv
from . import register
from .cherub import CHERUB_TIERS, faces
from .ophan import wheels
from .seraph import wings

FIRMAMENT_Y = 0.85
DOME_R = 1.95
DOME_SQUASH = 0.30  # a low canopy, so the throne clears it
THRONE_Y = FIRMAMENT_Y + 1.15


def firmament(scene, y0=FIRMAMENT_Y, radius=DOME_R):
    """A hemisphere of terrible crystal, stretched forth over their heads."""
    gl, t = scene.gl, scene.t
    lat_rings, lon_arcs = 5, 16
    for li in range(1, lat_rings + 1):
        phi = (li / (lat_rings + 0.6)) * (math.pi / 2.0)
        r = radius * math.cos(phi)
        y = y0 + radius * math.sin(phi) * DOME_SQUASH
        n = max(24, int(2.0 * math.pi * r * scene.cam.K / scene.cam.dist / 0.9))
        for i in range(n):
            a = 2.0 * math.pi * i / n + t * 0.05 * (1 if li % 2 else -1)
            p = (r * math.cos(a), y, r * math.sin(a))
            # A crystal is mostly the light it fails to hold on to.
            sparkle = hashf(li * 977 + i * 13)
            twinkle = 0.5 + 0.5 * math.sin(t * 1.7 + sparkle * 19.0)
            scene.dot(p, gl.crystal, scene.pal.crystal, k=0.30 + 0.55 * twinkle)
    for ai in range(lon_arcs):
        a = 2.0 * math.pi * ai / lon_arcs + t * 0.03
        ca, sa = math.cos(a), math.sin(a)
        for si in range(22):
            phi = (si / 21.0) * (math.pi / 2.0) * (lat_rings / (lat_rings + 0.6))
            r = radius * math.cos(phi)
            p = (r * ca, y0 + radius * math.sin(phi) * DOME_SQUASH, r * sa)
            scene.dot(p, gl.crystal, scene.pal.crystal, k=0.22)


def glory(scene, y0=THRONE_Y):
    """The brightness round about, and the bow that is in the cloud."""
    gl, t = scene.gl, scene.t
    # rays
    for i in range(62):
        a = 2.0 * math.pi * i / 62.0
        ca, sa = math.cos(a), math.sin(a)
        pulse = 0.62 + 0.38 * math.sin(t * 1.1 + i * 0.7)
        length = 0.30 + 0.34 * pulse
        for si in range(7):
            u = si / 6.0
            r = 0.16 + u * length
            p = (r * ca * 1.25, y0 + r * sa * 0.72, -0.12 * u)
            scene.dot(p, gl.crystal, scene.pal.glory, k=(1.0 - u * 0.62) * pulse, boost=0.45)
    # the bow in the cloud
    for i in range(120):
        u = i / 119.0
        a = math.pi * (0.06 + 0.88 * u)
        r = 1.02 + 0.03 * math.sin(t * 0.8)
        p = (r * math.cos(a) * 1.15, y0 - 0.18 + r * math.sin(a) * 0.66, -0.35)
        pr = scene.cam.project(p)
        if pr is None:
            continue
        sx, sy, d, lit = pr
        rgb = hsv(0.02 + 0.72 * u, 0.62, 0.30 + 0.42 * clamp01(lit + 0.35))
        if scene.flash > 0.0:
            from ..core import blend

            rgb = blend(rgb, (255, 255, 246), scene.flash * 0.85)
        scene.cv.plot(sx, sy, d - 0.6, gl.crystal[3], rgb)


def draw(scene, idx0=0):
    # "When the living creatures went, the wheels went by them" — so the wheels
    # sit low, beside and below; the creature stands; the firmament is stretched
    # over its head; the throne is over that.
    idx = wheels(scene, idx0, scale=0.58, origin=(0.0, -1.05, 0.0))
    idx = wings(scene, idx, scale=0.95, origin=(0.0, 0.16, 0.0), shoulder=1.25,
                tiers=CHERUB_TIERS)
    idx = faces(scene, idx, origin=(0.0, 0.16, 0.0), radius=0.44)
    firmament(scene)
    glory(scene)
    return idx


register("merkabah", "the whole vision: wheels, faces, wings, firmament, glory (Ezekiel 1)",
         draw, ext=(2.45, 2.30), fit=0.88, cy=0.25)
