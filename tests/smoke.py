#!/usr/bin/env python3
"""Plain-assert smoke tests.  No pytest, no dependencies.

    python tests/smoke.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ophanim import forms                                    # noqa: E402
from ophanim.cli import State, compose, main                 # noqa: E402
from ophanim.core import PALETTES, Canvas, Glyphs            # noqa: E402


class Args:
    speed = blink = lightning = 1.0
    quiet = False
    no_spin = False

    def __init__(self, form="merkabah", palette="beryl"):
        self.form, self.palette = form, palette


def rows(cv):
    return ["".join(r) for r in cv.ch]


def render(form="merkabah", palette="beryl", t=1.7, w=96, h=30, ascii_only=False, **kw):
    cv, st = Canvas(w, h, True), State(Args(form, palette))
    for k, v in kw.items():
        setattr(st, k, v)
    compose(cv, st, t, Glyphs(ascii_only))
    return cv


def test_every_form_and_palette_renders():
    for form in forms.ORDER:
        for palette in PALETTES:
            cv = render(form, palette)
            painted = sum(c != " " for r in rows(cv) for c in r)
            assert painted > 200, "%s/%s drew almost nothing (%d cells)" % (form, palette, painted)


def test_help_overlay_is_legible():
    """Regression: the panel backdrop was drawn *above* its own text, so every
    character lost the z-buffer test and the box came out empty."""
    text = "\n".join(rows(render(show_help=True)))
    for phrase in ("keys", "look away", "next palette"):
        assert phrase in text, "help overlay is missing %r" % phrase


def test_help_overlay_covers_the_geometry_behind_it():
    cv = render(show_help=True)
    body = rows(cv)
    band = [r for r in body if "look away" in r]
    assert band, "help row not found"
    assert "  q        look away" in band[0].replace("⠀", " "), \
        "help text is being overdrawn by geometry"


def test_ascii_mode_emits_only_ascii():
    for form in forms.ORDER:
        for help_open in (False, True):
            text = "".join(rows(render(form, ascii_only=True, show_help=help_open)))
            bad = {c for c in text if ord(c) > 127}
            assert not bad, "%s leaked non-ascii in --ascii mode (help=%s): %r" % (
                form, help_open, bad)


def test_blink_can_be_switched_off():
    lids = set("—–-~=")
    off = "".join(rows(render("ophan", blink_rate=0.0)))
    assert not (set(off) & lids), "lids drawn with blinking disabled"


def test_unknown_form_exits_cleanly():
    try:
        main(["nonsense-form", "--once"])
    except SystemExit as e:
        assert e.code, "a bad form name should be a non-zero exit"
    else:
        raise AssertionError("a bad form name should raise SystemExit")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print("  ok   %s" % t.__name__)
        except AssertionError as e:
            failed += 1
            print("  FAIL %s: %s" % (t.__name__, e))
    print("\n%d passed, %d failed" % (len(tests) - failed, failed))
    sys.exit(1 if failed else 0)
