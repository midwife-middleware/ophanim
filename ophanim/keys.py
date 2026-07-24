"""Non-blocking keyboard, such as it is.

Used as a context manager.  ``poll()`` returns a list of key names — bare
characters, or ``up``/``down``/``left``/``right``/``esc``.  If stdin is not a
terminal (piped, redirected, running under a harness) everything degrades to a
no-op and the animation simply runs uninterrupted.
"""

from __future__ import annotations

import os
import sys

_ARROWS_POSIX = {"A": "up", "B": "down", "C": "right", "D": "left"}
_ARROWS_WIN = {"H": "up", "P": "down", "M": "right", "K": "left"}


class Keys:
    def __init__(self, enabled=True):
        self.enabled = enabled and sys.stdin is not None and sys.stdin.isatty()
        self._fd = None
        self._saved = None
        self._win = os.name == "nt"

    def __enter__(self):
        if not self.enabled:
            return self
        if self._win:
            try:
                import msvcrt  # noqa: F401
            except ImportError:
                self.enabled = False
            return self
        try:
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(self._fd)
            tty.setcbreak(self._fd)
        except Exception:
            self.enabled = False
        return self

    def __exit__(self, *exc):
        if self._saved is not None:
            try:
                import termios

                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
            except Exception:
                pass
        return False

    # -- reading -----------------------------------------------------------
    def poll(self):
        if not self.enabled:
            return []
        return self._poll_win() if self._win else self._poll_posix()

    def _poll_win(self):
        import msvcrt

        out = []
        while msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                nxt = msvcrt.getwch() if msvcrt.kbhit() else ""
                out.append(_ARROWS_WIN.get(nxt, ""))
            elif ch == "\x1b":
                out.append("esc")
            elif ch == "\x03":
                raise KeyboardInterrupt
            else:
                out.append(ch)
        return [k for k in out if k]

    def _poll_posix(self):
        import select

        out = []
        while True:
            r, _, _ = select.select([sys.stdin], [], [], 0)
            if not r:
                break
            ch = sys.stdin.read(1)
            if not ch:
                break
            if ch == "\x1b":
                r2, _, _ = select.select([sys.stdin], [], [], 0.002)
                if not r2:
                    out.append("esc")
                    continue
                seq = sys.stdin.read(1)
                if seq == "[":
                    code = sys.stdin.read(1)
                    out.append(_ARROWS_POSIX.get(code, ""))
                else:
                    out.append("esc")
            elif ch == "\x03":
                raise KeyboardInterrupt
            else:
                out.append(ch)
        return [k for k in out if k]
