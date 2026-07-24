"""Command line, main loop, and the controls."""

from __future__ import annotations

import argparse
import math
import os
import shutil
import sys
import time

from . import __version__, forms
from .core import (
    Camera,
    Canvas,
    Glyphs,
    LAYER_PANEL,
    LAYER_PANEL_TEXT,
    PALETTES,
    Scene,
    RESET,
    dim,
    lightning,
    make_blink,
    shade,
)
from .keys import Keys

# Arrow glyphs are substituted in --ascii mode; a terminal that cannot draw
# the plumage cannot draw these either.
ASCII_KEYS = {"← →": "left/rt", "↑ ↓": "up/down"}

HELP = (
    ("space", "hold still / resume"),
    ("← →", "turn it"),
    ("↑ ↓", "tilt it"),
    ("f / F", "next / previous form"),
    ("c", "next palette"),
    ("+ -", "faster / slower"),
    ("[ ]", "closer / further"),
    ("w", "wings on / off"),
    ("b", "blinking on / off"),
    ("l", "lightning on / off"),
    ("r", "recentre"),
    ("?", "this"),
    ("q", "look away"),
)


class State:
    def __init__(self, args):
        self.form = args.form
        self.palette = args.palette
        self.speed = args.speed
        self.yaw = 0.0
        self.pitch = 0.0
        self.zoom = 1.0
        self.paused = False
        self.blink_rate = args.blink
        self.bolt_rate = args.lightning
        self.show_help = False
        self.chrome = not args.quiet
        self.spin = not args.no_spin

    def recentre(self):
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.speed = 1.0


def enable_vt():
    if os.name == "nt":
        try:
            import ctypes

            k = ctypes.windll.kernel32
            k.SetConsoleMode(k.GetStdHandle(-11), 7)
        except Exception:
            pass
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def compose(cv, st, t, gl):
    form = forms.get(st.form)
    pal = PALETTES[st.palette]
    flash = lightning(t, st.bolt_rate)
    yaw = st.yaw + (t * 0.11 if st.spin else 0.0)
    cam = Camera(cv.w, cv.h, form.ext_x, form.ext_y, yaw=yaw, pitch=st.pitch,
                 zoom=st.zoom, fit=form.fit, cy=form.cy)
    scene = Scene(cv, cam, t, gl, pal, make_blink(st.blink_rate), flash)

    cv.clear()
    form.draw(scene)

    if st.chrome:
        chrome(cv, st, pal, t, flash, gl)
    if st.show_help:
        help_overlay(cv, pal, gl)
    return scene


def chrome(cv, st, pal, t, flash, gl):
    faint = dim(shade(pal.text, 0.28), 1.0)
    bright = shade(pal.text, 0.92)
    cv.stamp(2, 1, "ophanim", faint)
    right = "%s %s %s" % (st.form, "-" if gl.ascii_only else "·", st.palette)
    cv.stamp(cv.w - len(right) - 2, 1, right, faint)

    pulse = 0.55 + 0.45 * math.sin(t * 0.8)
    if flash > 0.02:
        pulse = min(1.0, pulse + flash)
    title = "B E   N O T   A F R A I D"
    cv.stamp((cv.w - len(title)) // 2, cv.h - 2, title, dim(bright, pulse))

    hint = "? keys" if not st.show_help else ""
    if hint:
        cv.stamp(2, cv.h - 2, hint, faint)
    if st.paused:
        cv.stamp(cv.w - 8, cv.h - 2, "held", faint)


def help_overlay(cv, pal, gl):
    bright = shade(pal.text, 0.95)
    faint = shade(pal.text, 0.45)
    w, pad = 30, 3
    x = (cv.w - w) // 2
    y = max(1, (cv.h - len(HELP) - 4) // 2)
    for row in range(len(HELP) + 4):
        for col in range(w + pad * 2):
            cv.plot(x - pad + col, y - 2 + row, LAYER_PANEL, " ", (0, 0, 0))
    cv.stamp(x, y, "keys", faint, LAYER_PANEL_TEXT)
    for i, (k, what) in enumerate(HELP):
        if gl.ascii_only:
            k = ASCII_KEYS.get(k, k)
        cv.stamp(x, y + 2 + i, k.ljust(8), bright, LAYER_PANEL_TEXT)
        cv.stamp(x + 9, y + 2 + i, what, faint, LAYER_PANEL_TEXT)


def handle(keys, st, out):
    """Returns False when it is time to stop."""
    for k in keys:
        if k in ("q", "esc"):
            return False
        elif k == " ":
            st.paused = not st.paused
        elif k == "left":
            st.yaw -= 0.12
        elif k == "right":
            st.yaw += 0.12
        elif k == "up":
            st.pitch = max(-1.35, st.pitch - 0.08)
        elif k == "down":
            st.pitch = min(1.35, st.pitch + 0.08)
        elif k == "f":
            st.form = forms.cycle(st.form, 1)
        elif k == "F":
            st.form = forms.cycle(st.form, -1)
        elif k == "c":
            names = list(PALETTES)
            st.palette = names[(names.index(st.palette) + 1) % len(names)]
        elif k in ("+", "="):
            st.speed = min(6.0, st.speed * 1.25)
        elif k in ("-", "_"):
            st.speed = max(0.05, st.speed / 1.25)
        elif k == "]":
            st.zoom = min(3.0, st.zoom * 1.12)
        elif k == "[":
            st.zoom = max(0.4, st.zoom / 1.12)
        elif k == "b":
            st.blink_rate = 0.0 if st.blink_rate else 1.0
        elif k == "l":
            st.bolt_rate = 0.0 if st.bolt_rate else 1.0
        elif k == "s":
            st.spin = not st.spin
        elif k == "r":
            st.recentre()
        elif k == "?":
            st.show_help = not st.show_help
        elif k == "h":
            st.chrome = not st.chrome
    return True


def build_parser():
    ap = argparse.ArgumentParser(
        prog="ophanim",
        description="a wheel within a wheel, full of eyes round about",
        epilog="press ? once it is running",
    )
    ap.add_argument("form", nargs="?", default="merkabah",
                    help="which apparition (default: merkabah); --list to see them")
    ap.add_argument("-p", "--palette", default="beryl", choices=sorted(PALETTES),
                    help="colour scheme (default: beryl)")
    ap.add_argument("--fps", type=float, default=30.0, help="frames per second")
    ap.add_argument("--duration", type=float, default=0.0, help="seconds to run (0 = forever)")
    ap.add_argument("--speed", type=float, default=1.0, help="rotation speed multiplier")
    ap.add_argument("--blink", type=float, default=1.0, help="blink rate; 0 for an unblinking stare")
    ap.add_argument("--lightning", type=float, default=1.0, help="strike rate; 0 for calm weather")
    ap.add_argument("--no-spin", action="store_true", help="hold the viewpoint still")
    ap.add_argument("--ascii", action="store_true", help="ASCII glyphs, for terminals of little faith")
    ap.add_argument("--no-color", action="store_true", help="monochrome")
    ap.add_argument("--no-keys", action="store_true", help="ignore the keyboard")
    ap.add_argument("--quiet", action="store_true", help="omit the reassurance")
    ap.add_argument("--once", action="store_true", help="render a single frame and exit")
    ap.add_argument("--at", type=float, default=1.7, help="timestamp to render with --once")
    ap.add_argument("--size", metavar="WxH", help="force terminal size, e.g. 120x40")
    ap.add_argument("--list", action="store_true", help="list forms and palettes, then exit")
    ap.add_argument("--version", action="version", version="ophanim " + __version__)
    return ap


def show_list(out):
    out.write("forms:\n")
    for name in forms.ORDER:
        f = forms.REGISTRY[name]
        out.write("  %-10s %s\n" % (name, f.note))
    out.write("\npalettes:\n")
    for name in sorted(PALETTES):
        out.write("  %-10s %s\n" % (name, PALETTES[name].note))
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.list:
        return show_list(sys.stdout)
    forms.get(args.form)  # fail early on a bad name

    enable_vt()
    color = not args.no_color and os.environ.get("NO_COLOR") is None
    gl = Glyphs(args.ascii)
    st = State(args)
    out = sys.stdout

    def term_size():
        if args.size:
            try:
                w, h = args.size.lower().split("x")
                return max(20, int(w)), max(8, int(h))
            except ValueError:
                raise SystemExit("--size wants something like 120x40")
        c = shutil.get_terminal_size((100, 32))
        return c.columns, max(10, c.lines - 1)

    w, h = term_size()
    cv = Canvas(w, h, color)

    if args.once:
        compose(cv, st, args.at * args.speed, gl)
        cv.flush(out, plain=True)
        out.write(("\n" + RESET) if color else "\n")
        out.flush()
        return 0

    out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
    out.flush()
    period = 1.0 / max(1.0, args.fps)
    wall0 = time.perf_counter()
    show = 0.0  # animation clock, which pausing stops but the wall clock does not
    last = wall0
    try:
        with Keys(enabled=not args.no_keys) as keys:
            while True:
                now = time.perf_counter()
                if args.duration and now - wall0 >= args.duration:
                    break
                if not handle(keys.poll(), st, out):
                    break
                if not st.paused:
                    show += (now - last) * st.speed
                last = now

                nw, nh = term_size()
                if (nw, nh) != (w, h):
                    w, h = nw, nh
                    cv = Canvas(w, h, color)
                    out.write("\x1b[2J")
                compose(cv, st, show, gl)
                cv.flush(out)

                slack = period - (time.perf_counter() - now)
                if slack > 0:
                    time.sleep(slack)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\x1b[?25h\x1b[?1049l")
        out.flush()
    return 0
