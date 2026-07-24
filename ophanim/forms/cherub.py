"""Four faces, on a drum that turns.

    "As for the likeness of their faces, they four had the face of a man, and
     the face of a lion, on the right side: and they four had the face of an
     ox on the left side; they four also had the face of an eagle."
                                                          — Ezekiel 1:10

The faces are not portraits.  They are silhouettes packed with eyes, because
that is what the text actually describes and because a cartoon lion in a
terminal would be a betrayal of everyone involved.

Mask legend — edit these freely, they are just text:

    ``#``   flesh, which is to say eyes
    ``.``   dim edge
    ``+``   mane or plumage
    ` `     nothing
    else    drawn literally (horns, beaks), in bone
"""

from __future__ import annotations

import math

from ..core import clamp01, hashf
from . import register
from .seraph import core_of_eyes, wings

MAN = (
    "    .#####.    ",
    "   .#######.   ",
    "   #########   ",
    "   #########   ",
    "   .#######.   ",
    "    #######    ",
    "     #####     ",
    "      ###      ",
)

LION = (
    "  +  + + +  +  ",
    " + .#######. + ",
    "+ .#########. +",
    "+ ########### +",
    " +.#########.+ ",
    " + .#######. + ",
    "  +  #####  +  ",
    "   +   #   +   ",
)

OX = (
    "╲             ╱",
    " ╲           ╱ ",
    "  ╲.#######.╱  ",
    "   #########   ",
    "   #########   ",
    "   .#######.   ",
    "    #######    ",
    "     #####     ",
)

EAGLE = (
    "    .#####.    ",
    "   .#######.   ",
    "   #########   ",
    "   .#######.   ",
    "    ##>>>##    ",
    "     >>>>>     ",
    "      >>>      ",
    "       >       ",
)

FACES = (MAN, LION, OX, EAGLE)

ASCII_SUBST = {"╲": "\\", "╱": "/"}

DRUM_RADIUS = 0.52


def faces(scene, idx0=0, origin=(0.0, 0.0, 0.0), radius=DRUM_RADIUS, spin=0.34):
    """Four billboards on a turning drum.  Edge-on, a face closes to a line."""
    cam, gl = scene.cam, scene.gl
    ox, oy, oz = origin
    idx = idx0
    for k, mask in enumerate(FACES):
        theta = scene.t * spin + k * math.pi / 2.0
        normal = (math.sin(theta), 0.0, math.cos(theta))
        facing = cam.facing(normal)
        if facing <= 0.06:
            continue  # turned away; it is still there

        centre = (ox + radius * normal[0], oy, oz + radius * normal[2])
        pr = cam.project(centre)
        if pr is None:
            continue
        fx, fy, fdepth, flit = pr

        rows = len(mask)
        cols = max(len(r) for r in mask)
        # Lay the mask out in screen cells so the glyphs stay crisp, and
        # squeeze horizontally by the facing angle — that *is* foreshortening.
        # The face is the point of the whole exercise; let it read.
        lit = clamp01(flit * (0.42 + 0.58 * facing) + 0.20)
        for ry, line in enumerate(mask):
            sy = fy + (ry - (rows - 1) / 2.0)
            for rx, ch in enumerate(line):
                if ch == " ":
                    continue
                sx = fx + (rx - (cols - 1) / 2.0) * facing
                depth = fdepth + 0.01
                idx += 1
                # Without this the face is a neat grid of identical eyes, which
                # reads as bubble wrap.  Vary each one and it becomes a crowd.
                cell = clamp01(lit + 0.26 * (hashf(k * 131 + ry * 17 + rx) - 0.45))
                if ch == "#":
                    lit_here = cell
                    lvl = int((1.0 - lit_here) * (len(gl.eyes) - 1) + 0.5)
                    if scene.blink(idx, scene.t):
                        g, stops, k2 = gl.lids[lvl], scene.pal.wheel, 0.55
                    else:
                        g, stops, k2 = gl.eyes[lvl], scene.pal.eye, 1.0
                    scene.cv.plot(sx, sy, depth, g, scene.tint(stops, lit_here, k2))
                elif ch == ".":
                    lvl = int((1.0 - cell) * (len(gl.rim) - 1) + 0.5)
                    scene.cv.plot(sx, sy, depth, gl.rim[lvl], scene.tint(scene.pal.wheel, lit, 0.7))
                elif ch == "+":
                    lvl = int((1.0 - cell) * (len(gl.wing) - 1) + 0.5)
                    scene.cv.plot(sx, sy, depth, gl.wing[lvl], scene.tint(scene.pal.wing, lit))
                else:
                    g = ASCII_SUBST.get(ch, ch) if gl.ascii_only else ch
                    scene.cv.plot(sx, sy, depth, g, scene.tint(scene.pal.text, lit, 0.9))
    return idx


# Four wings for the cherub — "and every one had four wings" (Ezekiel 1:6).
CHERUB_TIERS = (
    (0.34, 1.20, 0.46, 1.30, +0.40, 0.0),
    (-0.26, -0.44, -1.16, 1.22, -0.40, 3.1),
)


def draw(scene, idx0=0):
    idx = wings(scene, idx0, shoulder=0.92, tiers=CHERUB_TIERS)
    # "Their wings were joined one to another" (Ezekiel 1:9) — they need
    # something to be joined *to*, or the head floats in a gap.
    idx = core_of_eyes(scene, idx, radius=0.30, count=46, origin=(0.0, -0.16, 0.0))
    return faces(scene, idx)


register("cherub", "they four had the face of a man, a lion, an ox, an eagle (Ezekiel 1:10)",
         draw, ext=(2.15, 1.50), fit=0.76)
