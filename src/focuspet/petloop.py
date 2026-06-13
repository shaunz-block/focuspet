"""The pet animation that runs inside the iTerm window during a focus session.

Lifecycle:
* Ensure there is an active session (the plugin normally creates it first;
  running standalone for testing creates one too), record our PID so the
  plugin can signal us, then animate the countdown.
* Closing the window (SIGHUP), the menu-bar "放弃" (SIGTERM), or Ctrl-C all
  count as abandoning the session.
* When the timer reaches zero we complete the session (feed + decorate +
  maybe level up) and linger on a celebration screen until Ctrl-C.
"""
from __future__ import annotations

import os
import signal
import sys
import time

from . import render, session, state

_STOP = {"flag": False}


def _on_signal(signum, frame):  # noqa: ANN001
    _STOP["flag"] = True


def _draw(lines) -> None:
    out = ["\033[H"]
    for line in lines:
        out.append(line + "\033[K\n")
    out.append("\033[J")
    sys.stdout.write("".join(out))
    sys.stdout.flush()


def _run() -> None:
    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGHUP, _on_signal)

    session.start()  # no-op if a session is already active
    data = state.load()
    if not session.is_active(data):
        return
    session.set_pid(os.getpid())
    expected = data["session"]["start"]

    outcome = "complete"
    frame = 0
    try:
        while True:
            if _STOP["flag"]:
                outcome = "abandon"
                break
            data = state.load()
            sess = data.get("session")
            if not sess or sess.get("start") != expected:
                outcome = "abandon"  # cleared/replaced from outside
                break
            remaining = session.remaining_seconds(data) or 0
            if remaining <= 0:
                outcome = "complete"
                break
            _draw(render.focus_frame(data, remaining, frame))
            frame ^= 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        outcome = "abandon"

    if outcome == "complete":
        res = session.complete(expected)
        if res:
            f = 0
            try:
                while True:
                    _draw(render.celebrate_frame(res["data"], res["minutes"], res["glyph"], res["leveled"], f))
                    f ^= 1
                    time.sleep(0.6)
            except KeyboardInterrupt:
                pass
    else:
        session.abandon(expected)  # idempotent
        _draw(render.abandon_frame(state.load()))
        time.sleep(2.5)


def main() -> None:
    sys.stdout.write("\033[?25l\033[2J")  # hide cursor, clear
    sys.stdout.flush()
    try:
        _run()
    finally:
        sys.stdout.write("\033[?25h\n")  # restore cursor
        sys.stdout.flush()
