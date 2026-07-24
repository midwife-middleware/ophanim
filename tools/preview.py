#!/usr/bin/env python3
"""Render frames to an HTML page and serve it, so you can actually see colour.

Designing a form against a monochrome terminal dump will mislead you — ask me
how I know.  This renders every form (or the ones you name) at a real size,
with real 24-bit colour, and opens a local server.

    python tools/preview.py                 # every form, one frame each
    python tools/preview.py merkabah -t 0,4,8,12
    python tools/preview.py cherub -p sapphire --size 140x44 --serve
"""

from __future__ import annotations

import argparse
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ophanim import forms  # noqa: E402
from ophanim.cli import State  # noqa: E402
from ophanim.core import Canvas, Glyphs  # noqa: E402


class FakeArgs:
    def __init__(self, form, palette, blink, bolt, spin):
        self.form, self.palette = form, palette
        self.speed, self.blink, self.lightning = 1.0, blink, bolt
        self.quiet, self.no_spin = False, not spin


def render(form, palette, t, w, h, ascii_only, blink, bolt, spin):
    from ophanim.cli import compose

    cv = Canvas(w, h, True)
    st = State(FakeArgs(form, palette, blink, bolt, spin))
    compose(cv, st, t, Glyphs(ascii_only))
    return cv


def to_html(cv):
    rows = []
    for y in range(cv.h):
        parts, last, run = [], None, []
        for x in range(cv.w):
            c, col = cv.ch[y][x], cv.fg[y][x]
            if c == " ":
                col = None
            if col != last:
                if run:
                    parts.append((last, "".join(run)))
                run, last = [], col
            run.append(c)
        if run:
            parts.append((last, "".join(run)))
        rows.append("".join(
            html.escape(txt) if col is None
            else '<span style="color:rgb(%d,%d,%d)">%s</span>' % (col[0], col[1], col[2], html.escape(txt))
            for col, txt in parts
        ))
    return "\n".join(rows)


PAGE = """<!doctype html><meta charset="utf-8"><title>ophanim preview</title>
<style>
 body{{margin:0;background:#05060a;color:#5c6b78;
      font:13px/1.5 ui-monospace,'Cascadia Mono','DejaVu Sans Mono',monospace}}
 h2{{font:600 12px/1 inherit;letter-spacing:.14em;text-transform:uppercase;
     color:#3f4c58;margin:26px 16px 8px}}
 pre{{font:15px/15px ui-monospace,'Cascadia Mono','DejaVu Sans Mono',monospace;
      margin:0;padding:10px 16px;white-space:pre}}
</style>
{body}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("forms", nargs="*", default=None)
    ap.add_argument("-p", "--palette", default="beryl")
    ap.add_argument("-t", "--times", default="1.7")
    ap.add_argument("--size", default="120x38")
    ap.add_argument("--ascii", action="store_true")
    ap.add_argument("--blink", type=float, default=1.0)
    ap.add_argument("--lightning", type=float, default=0.0)
    ap.add_argument("--spin", action="store_true")
    ap.add_argument("-o", "--out", default="preview.html")
    ap.add_argument("--serve", type=int, nargs="?", const=8731, default=None)
    args = ap.parse_args()

    w, h = (int(v) for v in args.size.lower().split("x"))
    times = [float(v) for v in args.times.split(",")]
    names = args.forms or forms.ORDER

    body = []
    for name in names:
        for t in times:
            cv = render(name, args.palette, t, w, h, args.ascii,
                        args.blink, args.lightning, args.spin)
            body.append("<h2>%s · %s · t=%g</h2><pre>%s</pre>"
                        % (html.escape(name), html.escape(args.palette), t, to_html(cv)))

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(PAGE.format(body="\n".join(body)))
    print("wrote %s (%d panel%s)" % (args.out, len(body), "" if len(body) == 1 else "s"))

    if args.serve:
        import http.server
        import socketserver

        os.chdir(os.path.dirname(os.path.abspath(args.out)) or ".")
        print("http://127.0.0.1:%d/%s" % (args.serve, os.path.basename(args.out)))
        with socketserver.TCPServer(("127.0.0.1", args.serve),
                                    http.server.SimpleHTTPRequestHandler) as srv:
            srv.serve_forever()


if __name__ == "__main__":
    main()
