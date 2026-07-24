# ophanim

A biblically accurate terminal toy. Wheels within wheels, rims beaded with eyes
that blink on their own schedules, six wings that are also full of eyes, four
faces on a head that turns, a canopy of terrible crystal, and a throne above it.

No dependencies. Nothing to install. Runs anywhere Python and ANSI do.

```sh
python -m ophanim
```

Press `?` for keys, `q` to look away.

![the merkabah, turning](docs/demo.gif)

---

## The bestiary

```sh
python -m ophanim <form>
```

| form | what it is |
| --- | --- |
| `merkabah` | the whole vision, assembled — the default (Ezekiel 1) |
| `ophan` | a wheel in the middle of a wheel (Ezekiel 1:16) |
| `seraph` | six wings, and the wings full of eyes (Isaiah 6:2) |
| `cherub` | the face of a man, a lion, an ox, an eagle (Ezekiel 1:10) |
| `host` | whither the spirit was to go, they went (Ezekiel 1:12) |

![the five forms](docs/bestiary.png)

Five palettes: `beryl` (default), `sapphire`, `ember`, `bone`, `storm`.
`python -m ophanim --list` prints them with their citations.

```sh
python -m ophanim cherub -p storm      # four faces in a whirlwind out of the north
python -m ophanim host -p bone         # a field of wheels, in greyscale
python -m ophanim ophan --speed 0.2    # slow enough to watch a single eye
```

## Keys

| | |
| --- | --- |
| `space` | hold still / resume |
| `←` `→` | turn it |
| `↑` `↓` | tilt it |
| `f` / `F` | next / previous form |
| `c` | next palette |
| `+` `-` | faster / slower |
| `[` `]` | further / closer |
| `b` | blinking on / off |
| `l` | lightning on / off |
| `s` | stop the viewpoint drifting |
| `h` | hide the chrome |
| `r` | recentre |
| `q` | look away |

Everything also has a flag — `--speed`, `--blink 0`, `--lightning 0`, `--ascii`,
`--no-color`, `--quiet`, `--fps`, `--size 140x44`. `--once` renders a single
frame with plain newlines, so it pipes and redirects cleanly.

## ꙮ

The nearest eyes are drawn with **U+A66E CYRILLIC LETTER MULTIOCULAR O**.

It exists because a 15th-century Slavonic psalter needed to write *серафими
многоочитїи* — "many-eyed seraphim" — and one **O** was not enough. It is the
only character in Unicode invented for this specific purpose. Using it for
anything else would be a waste.

If your font lacks it: `--ascii`.

## Adding a form

This is the part worth hacking on. A form is a function that draws one
apparition into a `Scene`, which hands you a projected point and the right
colour for its depth. Write a module in `ophanim/forms/`, call `register()`, add
the name to `_MODULES`:

```python
from ..core import hashf
from . import register

def draw(scene, idx0=0):
    for i in range(200):
        y = -1.0 + 2.0 * (i / 199)
        p = (0.4 * (hashf(i) - 0.5), y, 0.4 * (hashf(i + 500) - 0.5))
        scene.eye(p, idx0 + i)          # blinks by itself
    return idx0 + 200

register("pillar", "a pillar of eyes, minding its own business", draw,
         ext=(1.2, 1.2), fit=0.85)
```

The primitives are `scene.eye(p, idx)`, `scene.dot(p, ramp, stops)` for shaded
texture, and `scene.mark(p, char, stops)` for a literal character. Depth cueing,
blinking, colour, and the lightning flash are handled for you.

`ext` is the form's nominal half-size in world units. `fit` is a fudge factor,
and it is a fudge factor on purpose: a point that is both far off-axis and close
to the eye gets magnified by the perspective divide, so the nominal extent
under-counts how much room a form really needs. Solving that exactly means a
bounding pass every frame. Looking at it and picking a number does not.

To look at it:

```sh
python tools/preview.py pillar --serve
```

That renders to an HTML page with real 24-bit colour and serves it locally.
`python tools/record.py pillar -o out.gif` will record one, and `--sheet`
rebuilds the contact sheet above.
Designing against a monochrome terminal dump will mislead you — the wings in
this repo spent two revisions looking like brickwork before anyone noticed.

The faces in `cherub` are ASCII masks you can edit directly. `#` is flesh, which
is to say eyes; `.` is a dim edge; `+` is mane or plumage; anything else is
drawn literally, which is how the ox got horns.

## Tests

```sh
python tests/smoke.py
```

Plain asserts, no pytest, no dependencies. They exist because the two bugs
found after publishing were both *silent* — a help panel that drew its own
backdrop on top of its text, and `--ascii` mode leaking a `·` from the corner
chrome. Neither raised anything; both just looked slightly wrong.

## How it works

- `core.py` — 3×3 matrices, a z-buffered character canvas, a perspective camera,
  palettes, and the `Scene` façade every form draws through.
- `forms/` — the bestiary. Each module registers itself at import.
- `keys.py` — raw non-blocking keyboard; degrades to a no-op when stdin is not a
  terminal, so piping still works.
- `cli.py` — argument parsing, the main loop, and the controls.
- `tools/` — a preview server and a GIF recorder. These are the only things in
  the repo with dependencies: Pillow, and ffmpeg if you have it (its palette is
  much better than Pillow's; the recorder falls back gracefully if you don't).

Depth drives everything: glyph density, palette position, and z-buffer priority
all come from one projected `lit` value. Roughly 2–5 ms per frame at 120×40, so
the default 30 fps costs about a tenth of one core.

It runs in the alternate screen buffer. Your scrollback is returned to you
unharmed.

## Licence

MIT. Do whatever you want with it.
