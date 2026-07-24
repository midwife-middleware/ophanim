"""Geometry, colour, and the character canvas.

Everything here is deliberately dependency-free and small enough to read in one
sitting.  Forms (see ``ophanim.forms``) are written against :class:`Scene`,
which hands them a projected point and the right colour for its depth.
"""

from __future__ import annotations

import math

ASPECT = 2.0  # a terminal cell is about twice as tall as it is wide
RESET = "\x1b[0m"

# Overlay depths, all above any geometry.  These are named because getting the
# order wrong fails silently: text drawn *below* the panel it sits on loses
# every cell to it, and you get an empty box with no error anywhere.
LAYER_CHROME = 1e9       # corner labels, the reassurance
LAYER_PANEL = 2e9        # the help panel backdrop
LAYER_PANEL_TEXT = 3e9   # what is written on it


# ──────────────────────────────────────────────────────────── linear algebra


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def mul(A, B):
    return tuple(
        tuple(A[i][0] * B[0][j] + A[i][1] * B[1][j] + A[i][2] * B[2][j] for j in range(3))
        for i in range(3)
    )


def xform(M, v):
    x, y, z = v
    return (
        M[0][0] * x + M[0][1] * y + M[0][2] * z,
        M[1][0] * x + M[1][1] * y + M[1][2] * z,
        M[2][0] * x + M[2][1] * y + M[2][2] * z,
    )


def hashf(i):
    """Deterministic pseudo-random float in [0, 1) — one per eye, forever."""
    x = math.sin(i * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def clamp01(t):
    return 0.0 if t < 0.0 else 1.0 if t > 1.0 else t


# ─────────────────────────────────────────────────────────────────── colour


def shade(stops, t):
    """Sample a list of ``(position, rgb)`` stops at t ∈ [0, 1]."""
    t = clamp01(t)
    prev = stops[0]
    for stop in stops[1:]:
        if t <= stop[0]:
            span = stop[0] - prev[0] or 1.0
            f = (t - prev[0]) / span
            a, b = prev[1], stop[1]
            return (
                int(a[0] + (b[0] - a[0]) * f),
                int(a[1] + (b[1] - a[1]) * f),
                int(a[2] + (b[2] - a[2]) * f),
            )
        prev = stop
    return stops[-1][1]


def dim(rgb, k):
    return (int(rgb[0] * k), int(rgb[1] * k), int(rgb[2] * k))


def blend(a, b, f):
    return (
        int(a[0] + (b[0] - a[0]) * f),
        int(a[1] + (b[1] - a[1]) * f),
        int(a[2] + (b[2] - a[2]) * f),
    )


def hsv(h, s, v):
    """h ∈ [0, 1). For the bow that is in the cloud in the day of rain."""
    i = int(h * 6.0) % 6
    f = h * 6.0 - int(h * 6.0)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))[i]
    return (int(r * 255), int(g * 255), int(b * 255))


# ───────────────────────────────────────────────────────────────── palettes
#
# Each palette assigns a ramp to every role a form can ask for.  Ramps run
# dark (far away) to bright (close enough to be a problem).


class Palette:
    __slots__ = ("name", "note", "wheel", "wing", "eye", "crystal", "glory", "text")

    def __init__(self, name, note, wheel, wing, eye, crystal, glory, text):
        self.name = name
        self.note = note
        self.wheel = wheel
        self.wing = wing
        self.eye = eye
        self.crystal = crystal
        self.glory = glory
        self.text = text


_BERYL = [(0.0, (16, 66, 64)), (0.35, (32, 148, 118)), (0.7, (176, 218, 122)), (1.0, (242, 255, 216))]
_EMBER = [(0.0, (34, 9, 5)), (0.38, (132, 38, 11)), (0.7, (224, 118, 24)), (1.0, (255, 226, 162))]
_CHERUB = [(0.0, (58, 44, 18)), (0.5, (206, 158, 58)), (1.0, (255, 251, 228))]
_ICE = [(0.0, (16, 38, 52)), (0.5, (86, 158, 186)), (1.0, (232, 250, 255))]
_SAPPHIRE = [(0.0, (14, 20, 70)), (0.45, (48, 78, 200)), (1.0, (222, 234, 255))]
_BONE = [(0.0, (44, 44, 48)), (0.5, (150, 150, 152)), (1.0, (248, 248, 244))]

PALETTES = {
    "beryl": Palette(
        "beryl", "wheels of beryl, wings like burning coals (Ezekiel 1:16, 1:13)",
        _BERYL, _EMBER, _CHERUB, _ICE, _SAPPHIRE, _BONE,
    ),
    "sapphire": Palette(
        "sapphire", "the throne, as the appearance of a sapphire stone (Ezekiel 1:26)",
        _SAPPHIRE,
        [(0.0, (20, 24, 58)), (0.4, (66, 74, 168)), (0.75, (128, 150, 236)), (1.0, (236, 242, 255))],
        [(0.0, (40, 52, 96)), (0.5, (150, 186, 244)), (1.0, (255, 255, 255))],
        _ICE,
        [(0.0, (60, 40, 90)), (0.5, (168, 120, 232)), (1.0, (250, 240, 255))],
        _BONE,
    ),
    "ember": Palette(
        "ember", "burning coals of fire going up and down (Ezekiel 1:13)",
        [(0.0, (48, 12, 4)), (0.4, (168, 52, 10)), (0.75, (248, 152, 32)), (1.0, (255, 240, 190))],
        _EMBER,
        [(0.0, (70, 26, 8)), (0.5, (238, 148, 40)), (1.0, (255, 250, 220))],
        [(0.0, (60, 30, 10)), (0.5, (208, 138, 60)), (1.0, (255, 244, 210))],
        [(0.0, (80, 24, 8)), (0.5, (255, 132, 36)), (1.0, (255, 252, 226))],
        [(0.0, (60, 40, 30)), (0.5, (170, 140, 120)), (1.0, (252, 244, 236))],
    ),
    "bone": Palette(
        "bone", "for those who prefer their revelation in greyscale",
        _BONE, _BONE, [(0.0, (60, 60, 62)), (0.5, (186, 186, 188)), (1.0, (255, 255, 255))],
        _BONE, _BONE, _BONE,
    ),
    "storm": Palette(
        "storm", "a whirlwind came out of the north, a great cloud (Ezekiel 1:4)",
        [(0.0, (22, 30, 42)), (0.4, (58, 84, 108)), (0.75, (140, 172, 196)), (1.0, (236, 246, 255))],
        [(0.0, (26, 24, 40)), (0.4, (72, 62, 108)), (0.75, (150, 132, 198)), (1.0, (238, 232, 255))],
        [(0.0, (68, 62, 40)), (0.5, (212, 196, 120)), (1.0, (255, 254, 236))],
        _ICE,
        [(0.0, (52, 46, 74)), (0.5, (156, 142, 216)), (1.0, (250, 248, 255))],
        _BONE,
    ),
}


# ──────────────────────────────────────────────────────────────────── glyphs

# Ordered nearest → farthest.  U+A66E CYRILLIC LETTER MULTIOCULAR O leads,
# because it is the only letter in Unicode that was invented to describe
# these things: "серафими многоочитїи", the many-eyed seraphim.
EYES_UNICODE = "ꙮ◉◎⊙○∘·"
EYES_ASCII = "@O0oc:."

LIDS_UNICODE = "—–--~~·"  # a lid drawn over a sleeping eye
LIDS_ASCII = "=---~~."

WING_UNICODE = "⣿⣷⣦⣄⣀⠄·"  # braille dither reads as feather barbs
WING_ASCII = "#%*+=:."

RIM_UNICODE = "•••····"  # the rim the eyes are set into
RIM_ASCII = "ooo...."

CRYSTAL_UNICODE = "✦✧⋄◇·· "  # the terrible crystal
CRYSTAL_ASCII = "*+xo.. "


class Glyphs:
    __slots__ = ("eyes", "lids", "wing", "rim", "crystal", "ascii_only")

    def __init__(self, ascii_only=False):
        self.ascii_only = ascii_only
        self.eyes = EYES_ASCII if ascii_only else EYES_UNICODE
        self.lids = LIDS_ASCII if ascii_only else LIDS_UNICODE
        self.wing = WING_ASCII if ascii_only else WING_UNICODE
        self.rim = RIM_ASCII if ascii_only else RIM_UNICODE
        self.crystal = CRYSTAL_ASCII if ascii_only else CRYSTAL_UNICODE


# ──────────────────────────────────────────────────────────────────── canvas


class Canvas:
    def __init__(self, w, h, color=True):
        self.w, self.h = w, h
        self.color = color
        self.clear()

    def clear(self):
        self.ch = [[" "] * self.w for _ in range(self.h)]
        self.fg = [[None] * self.w for _ in range(self.h)]
        self.zb = [[-1e9] * self.w for _ in range(self.h)]

    def plot(self, x, y, depth, ch, rgb):
        xi = int(x + 0.5)
        yi = int(y + 0.5)
        if 0 <= xi < self.w and 0 <= yi < self.h and depth > self.zb[yi][xi]:
            self.zb[yi][xi] = depth
            self.ch[yi][xi] = ch
            self.fg[yi][xi] = rgb

    def stamp(self, x, y, text, rgb, depth=LAYER_CHROME):
        """Overlay text above the geometry."""
        for i, c in enumerate(text):
            if c != " ":
                self.plot(x + i, y, depth, c, rgb)

    def flush(self, out, plain=False):
        buf = []
        last = None
        for y in range(self.h):
            if plain:
                if y:
                    buf.append("\n")
            else:
                buf.append("\x1b[%d;1H" % (y + 1))
            row, fgs = self.ch[y], self.fg[y]
            for x in range(self.w):
                c = row[x]
                if c == " ":
                    buf.append(" ")
                    continue
                col = fgs[x]
                if self.color and col != last:
                    buf.append("\x1b[38;2;%d;%d;%dm" % col)
                    last = col
                buf.append(c)
            if not plain:
                buf.append("\x1b[K")
        buf.append(RESET)
        out.write("".join(buf))
        out.flush()


# ──────────────────────────────────────────────────────────────────── camera


class Camera:
    """Perspective projection with a depth cue baked into every point."""

    def __init__(self, w, h, ext_x, ext_y, yaw=0.0, pitch=0.0, dist=4.3, zoom=1.0,
                 fit=1.0, cy=0.0):
        self.w, self.h = w, h
        self.dist = dist
        self.cx, self.cy = w / 2.0, h / 2.0
        # ``fit`` is a fudge factor, and it is a fudge factor on purpose: a
        # point that is both far off-axis and close to the eye gets magnified
        # by the perspective divide, so the nominal extent under-counts how
        # much room a form really needs.  Solving that exactly means a bounding
        # pass every frame.  Looking at it and picking a number does not.
        self.K = min(h * 0.48 / ext_y, (w / ASPECT) * 0.48 / ext_x) * dist * zoom * fit
        self.V = mul(rot_x(pitch), rot_y(yaw))
        self.reach = max(ext_x, ext_y)
        self.pivot = cy

    def project(self, p):
        """world point -> (col, row, depth, lit) or None if behind the eye."""
        x, y, z = xform(self.V, (p[0], p[1] - self.pivot, p[2]))
        zc = z + self.dist
        if zc < 0.4:
            return None
        f = self.K / zc
        lit = clamp01((self.dist + self.reach * 0.9 - zc) / (self.reach * 1.8))
        return (self.cx + x * f * ASPECT, self.cy - y * f, -zc, lit)

    def facing(self, normal):
        """How squarely a surface normal looks back at you: 1 dead-on, 0 edge-on."""
        return xform(self.V, normal)[2]

    def cell(self, depth):
        """World units per screen row at the given depth — for billboards."""
        return -depth / self.K


# ───────────────────────────────────────────────────────────────────── scene


class Scene:
    """What a form is handed. Draw by calling :meth:`eye`, :meth:`dot`, :meth:`mark`."""

    def __init__(self, cv, cam, t, gl, pal, blink, flash=0.0):
        self.cv = cv
        self.cam = cam
        self.t = t
        self.gl = gl
        self.pal = pal
        self.blink = blink
        self.flash = flash

    # -- colour ------------------------------------------------------------
    def tint(self, stops, lit, k=1.0):
        rgb = shade(stops, lit)
        if k != 1.0:
            rgb = dim(rgb, k)
        if self.flash > 0.0:
            rgb = blend(rgb, (255, 255, 246), self.flash * 0.85)
        return rgb

    # -- primitives --------------------------------------------------------
    def eye(self, p, idx, stops=None, bias=0.0, boost=0.0):
        """An eye that keeps its own counsel about when to blink."""
        pr = self.cam.project(p)
        if pr is None:
            return
        sx, sy, d, lit = pr
        lit = clamp01(lit + boost)
        lvl = int((1.0 - lit) * (len(self.gl.eyes) - 1) + 0.5)
        if self.blink(idx, self.t):
            self.cv.plot(sx, sy, d + bias, self.gl.lids[lvl],
                         self.tint(stops or self.pal.wheel, lit, 0.55))
        else:
            hot = self.pal.eye if lit > 0.5 else (stops or self.pal.wheel)
            self.cv.plot(sx, sy, d + bias, self.gl.eyes[lvl], self.tint(hot, lit))

    def dot(self, p, ramp, stops, bias=0.0, k=1.0, boost=0.0):
        pr = self.cam.project(p)
        if pr is None:
            return
        sx, sy, d, lit = pr
        lit = clamp01(lit + boost)
        lvl = int((1.0 - lit) * (len(ramp) - 1) + 0.5)
        ch = ramp[lvl]
        if ch != " ":
            self.cv.plot(sx, sy, d + bias, ch, self.tint(stops, lit, k))

    def mark(self, p, ch, stops, bias=0.0, k=1.0, boost=0.0):
        """A literal character at a world point — for beaks, horns, and text."""
        pr = self.cam.project(p)
        if pr is None:
            return
        sx, sy, d, lit = pr
        lit = clamp01(lit + boost)
        self.cv.plot(sx, sy, d + bias, ch, self.tint(stops, lit, k))


# ─────────────────────────────────────────────────────────────────── weather


def make_blink(rate):
    def blink(i, t):
        if rate <= 0:
            return False
        p = hashf(i)
        cycle = 2.4 + 5.5 * p
        return ((t * rate + p * cycle) % cycle) < 0.13

    return blink


def lightning(t, rate=1.0):
    """"Out of the fire went forth lightning" — Ezekiel 1:13.

    Returns 0..1.  Strikes arrive in irregular pairs and decay fast.
    """
    if rate <= 0:
        return 0.0
    period = 8.0 / rate
    n = int(t / period)
    out = 0.0
    for k in (n - 1, n):
        start = k * period + 3.5 * hashf(k * 7 + 3)
        for offset, weight in ((0.0, 1.0), (0.17 + 0.1 * hashf(k * 11), 0.55)):
            dt = t - start - offset
            if 0.0 <= dt < 0.26:
                out = max(out, weight * (1.0 - dt / 0.26) ** 2)
    return out
