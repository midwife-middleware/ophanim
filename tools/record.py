#!/usr/bin/env python3
"""Rasterise frames and assemble a GIF, for READMEs and for showing people.

The package itself has no dependencies.  This does: Pillow to draw, and
optionally ffmpeg for a much better palette than Pillow's.

    python tools/record.py merkabah -o docs/demo.gif
    python tools/record.py cherub -p storm --frames 90 --fps 24

Fonts are the interesting part.  No monospace font on a typical system has
U+A66E MULTIOCULAR O — it lives in Calibri and Segoe UI, which are
proportional.  So glyphs are looked up across a stack of fonts and each one is
drawn centred in a fixed cell, which sidesteps the proportional-width problem
entirely: we are not typesetting text, we are placing glyphs on a grid.
"""

from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from ophanim import forms  # noqa: E402
from ophanim.cli import State, compose  # noqa: E402
from ophanim.core import Canvas, Glyphs  # noqa: E402

# Monospace first (it sets the look), then wide-coverage symbol fonts, then
# whatever has the multiocular O.
FONT_STACK = (
    "CascadiaMono.ttf", "CascadiaCode.ttf", "DejaVuSansMono.ttf",
    "consola.ttf", "seguisym.ttf", "segoeui.ttf", "micross.ttf",
    "DejaVuSans.ttf", "arial.ttf",
)

FONT_DIRS = (
    "C:/Windows/Fonts",
    os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
    "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
    "/System/Library/Fonts", "/Library/Fonts",
)

BG = (5, 6, 10)


def find_font(name):
    for d in FONT_DIRS:
        direct = os.path.join(d, name)
        if os.path.exists(direct):
            return direct
        hits = glob.glob(os.path.join(d, "**", name), recursive=True)
        if hits:
            return hits[0]
    return None


def covers(path):
    """Set of codepoints a font can draw, or None if we cannot tell."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return None
    try:
        return set(TTFont(path, fontNumber=0, lazy=True).getBestCmap())
    except Exception:
        return set()


class FontStack:
    """Per-character font fallback, resolved once and cached."""

    def __init__(self, names, size):
        self.fonts = []
        for n in names:
            path = find_font(n)
            if not path:
                continue
            try:
                self.fonts.append((ImageFont.truetype(path, size), covers(path), n))
            except Exception:
                pass
        if not self.fonts:
            self.fonts = [(ImageFont.load_default(), None, "default")]
        self._pick = {}

    def for_char(self, ch):
        f = self._pick.get(ch)
        if f is None:
            cp = ord(ch)
            f = self.fonts[0][0]
            for font, cmap, _ in self.fonts:
                if cmap is None or cp in cmap:
                    f = font
                    break
            self._pick[ch] = f
        return f

    def report(self):
        return ", ".join(n for _, _, n in self.fonts)


SS = 3  # supersample factor


class Rasteriser:
    def __init__(self, cw, ch, stack):
        self.cw, self.ch, self.stack = cw, ch, stack
        self.masks = {}

    def mask(self, glyph):
        """Greyscale coverage for one glyph, centred in its cell. Cached."""
        m = self.masks.get(glyph)
        if m is None:
            # Draw at SSx and downsample: cheap antialiasing that keeps the
            # tiny glyphs (· ∘ ⠄) from disappearing entirely.  The *font* has
            # to be scaled up too, or every glyph lands at 1/SS size.
            s = SS
            big = Image.new("L", (self.cw * s, self.ch * s), 0)
            d = ImageDraw.Draw(big)
            font = self.stack.for_char(glyph)
            try:
                l, t, r, b = d.textbbox((0, 0), glyph, font=font)
            except Exception:
                l = t = 0
                r, b = self.cw, self.ch
            x = (self.cw * s - (r - l)) / 2 - l
            y = (self.ch * s - (b - t)) / 2 - t
            d.text((x, y), glyph, font=font, fill=255)
            m = big.resize((self.cw, self.ch), Image.LANCZOS)
            self.masks[glyph] = m
        return m

    def frame(self, cv):
        img = Image.new("RGB", (cv.w * self.cw, cv.h * self.ch), BG)
        for y in range(cv.h):
            row, fgs = cv.ch[y], cv.fg[y]
            for x in range(cv.w):
                g = row[x]
                if g == " ":
                    continue
                col = fgs[x]
                if col is None or max(col) < 8:
                    continue
                img.paste(col, (x * self.cw, y * self.ch), self.mask(g))
        return img


class Args:
    def __init__(self, form, palette, blink, bolt, spin):
        self.form, self.palette = form, palette
        self.speed, self.blink, self.lightning = 1.0, blink, bolt
        self.quiet, self.no_spin = True, not spin


def write_gif_ffmpeg(paths, out, fps):
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    d = os.path.dirname(paths[0])
    pal = os.path.join(d, "palette.png")
    pat = os.path.join(d, "f%05d.png")
    common = ["-hide_banner", "-loglevel", "error", "-y"]
    try:
        subprocess.run([ff, *common, "-framerate", str(fps), "-i", pat,
                        "-vf", "palettegen=max_colors=256:stats_mode=diff", pal],
                       check=True)
        subprocess.run([ff, *common, "-framerate", str(fps), "-i", pat, "-i", pal,
                        "-lavfi", "paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                        "-loop", "0", out], check=True)
        return True
    except subprocess.CalledProcessError:
        return False


def write_gif_pillow(images, out, fps):
    frames = [im.quantize(colors=255, method=Image.MEDIANCUT) for im in images]
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=int(1000 / fps), loop=0, optimize=True, disposal=2)


def sheet(args):
    """One still per form, tiled two across — the whole bestiary at a glance."""
    cols = 2
    w, h = (int(v) for v in args.size.lower().split("x"))
    cw, ch = (int(v) for v in args.cell.lower().split("x"))
    stack = FontStack(FONT_STACK, (args.font_size or ch - 2) * SS)
    ras = Rasteriser(cw, ch, stack)
    label = stack.for_char("a")

    tiles = []
    for name in forms.ORDER:
        cv = Canvas(w, h, True)
        st = State(Args(name, args.palette, args.blink, 0.0, not args.no_spin))
        compose(cv, st, args.start + 1.7, Glyphs(args.ascii))
        tiles.append((name, ras.frame(cv)))

    tw, th = tiles[0][1].size
    rows = (len(tiles) + cols - 1) // cols
    pad, cap = 14, 30
    outim = Image.new("RGB", (cols * tw + pad * (cols + 1),
                              rows * (th + cap) + pad * (rows + 1)), BG)
    d = ImageDraw.Draw(outim)
    for i, (name, im) in enumerate(tiles):
        cx = pad + (i % cols) * (tw + pad)
        cy = pad + (i // cols) * (th + cap + pad)
        # Label above, not below: below reads as a caption for the next row.
        d.text((cx + 4, cy + 4), name, font=label, fill=(120, 140, 150))
        outim.paste(im, (cx, cy + cap))

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    outim.save(out)
    print("wrote %s (%dx%d, %d forms)" % (out, outim.width, outim.height, len(tiles)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("form", nargs="?", default="merkabah")
    ap.add_argument("-p", "--palette", default="beryl")
    ap.add_argument("-o", "--out", default="demo.gif")
    ap.add_argument("--frames", type=int, default=72)
    ap.add_argument("--fps", type=int, default=20)
    ap.add_argument("--size", default="104x32", help="terminal cells, WxH")
    ap.add_argument("--cell", default="9x18", help="pixels per cell, WxH")
    ap.add_argument("--font-size", type=int, default=0, help="default: cell height - 2")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--blink", type=float, default=1.0)
    ap.add_argument("--lightning", type=float, default=1.0)
    ap.add_argument("--no-spin", action="store_true")
    ap.add_argument("--ascii", action="store_true")
    ap.add_argument("--pillow", action="store_true", help="skip ffmpeg even if present")
    ap.add_argument("--still", action="store_true", help="write one PNG instead of a GIF")
    ap.add_argument("--sheet", action="store_true",
                    help="contact sheet of every form, as a PNG")
    args = ap.parse_args()

    if args.sheet:
        return sheet(args)
    forms.get(args.form)
    w, h = (int(v) for v in args.size.lower().split("x"))
    cw, ch = (int(v) for v in args.cell.lower().split("x"))
    stack = FontStack(FONT_STACK, (args.font_size or ch - 2) * SS)
    print("fonts:", stack.report())

    ras = Rasteriser(cw, ch, stack)
    cv = Canvas(w, h, True)
    st = State(Args(args.form, args.palette, args.blink, args.lightning, not args.no_spin))
    gl = Glyphs(args.ascii)

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)

    if args.still:
        compose(cv, st, args.start, gl)
        ras.frame(cv).save(out)
        print("wrote %s (%dx%d)" % (out, w * cw, h * ch))
        return

    images, tmp = [], tempfile.mkdtemp(prefix="ophanim-")
    paths = []
    try:
        for i in range(args.frames):
            t = args.start + i / args.fps * args.speed
            compose(cv, st, t, gl)
            im = ras.frame(cv)
            if args.pillow:
                images.append(im)
            else:
                p = os.path.join(tmp, "f%05d.png" % i)
                im.save(p)
                paths.append(p)
            if (i + 1) % 12 == 0 or i + 1 == args.frames:
                print("  %d/%d frames" % (i + 1, args.frames))

        if not args.pillow and write_gif_ffmpeg(paths, out, args.fps):
            how = "ffmpeg"
        else:
            if not images:
                images = [Image.open(p).convert("RGB") for p in paths]
            write_gif_pillow(images, out, args.fps)
            how = "pillow"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("wrote %s  (%s, %d frames, %dx%d, %.1f MB)"
          % (out, how, args.frames, w * cw, h * ch, os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
