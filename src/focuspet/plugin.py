"""SwiftBar plugin: renders the menu-bar item and dispatches click actions.

Runs under the system Python 3.9 with a minimal PATH — standard library only.
Click actions re-invoke this same file with `param1` (SwiftBar passes it as
argv[1]); `terminal=false refresh=true` runs the action silently then refreshes
the menu.
"""
from __future__ import annotations

import os
import signal
import sys

from . import config, launcher, render, session, state


def _self_path() -> str:
    return os.environ.get("SWIFTBAR_PLUGIN_PATH") or os.path.abspath(sys.argv[0])


def _action(label: str, param: str) -> str:
    return "%s | shell=%s param1=%s terminal=false refresh=true" % (label, _self_path(), param)


def _mood_emoji(hunger: float, mood: float) -> str:
    if mood < 30:
        return "🙀"
    if hunger < 30:
        return "🍽️"
    if mood >= 70:
        return "😺"
    return "🐱"


def _self_heal(data) -> None:
    """If a session is marked active but its loop process is gone, clean it up
    as an abandonment so the menu doesn't get stuck."""
    sess = data.get("session")
    if not sess:
        return
    pid = sess.get("pid")
    if pid and not session.pid_alive(pid):
        session.abandon(sess.get("start"))


def render_menu() -> None:
    data = state.load()
    _self_heal(data)
    data = state.load()

    species_icon = "🐱" if data["pet"].get("species") == "cat" else "🐶"
    if session.is_active(data):
        remaining = session.remaining_seconds(data) or 0
        if remaining > 0:
            print("🐾 %s" % render.mmss(remaining))
        else:
            print("🐾 结算中…")
    else:
        hunger, mood = state.effective_stats(data)
        print("%s %s" % (species_icon, _mood_emoji(hunger, mood)))

    print("---")
    print(render.header(data) + " | size=13")
    for line in render.stat_lines(data):
        print(line.strip() + " | font=Menlo size=12")
    print("---")

    if session.is_active(data):
        print(_action("✕ 放弃本次专注", "abandon"))
    else:
        mins = int(config.get("pomodoro_min"))
        print(_action("▶︎ 开始专注 (%dmin)" % mins, "start"))

    print(_action("🏠 查看小窝", "home"))
    decos = data["home"]["decorations"]
    print("已收集装饰：%d 件 | size=12" % len(decos))
    if decos:
        tail = " ".join(d.get("glyph", "?") for d in decos[-12:])
        print("  %s | size=14" % tail)
    print("---")
    print("刷新 | refresh=true")


def do_start() -> None:
    if not session.is_active(state.load()):
        session.start()
    launcher.open_loop()


def do_abandon() -> None:
    data = state.load()
    sess = data.get("session")
    if not sess:
        return
    pid = sess.get("pid")
    if pid and session.pid_alive(pid):
        try:
            os.kill(int(pid), signal.SIGTERM)  # the loop cleans up on signal
        except OSError:
            session.abandon(sess.get("start"))
    else:
        session.abandon(sess.get("start"))


def do_home() -> None:
    launcher.open_home()


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else "render"
    if action == "start":
        do_start()
    elif action == "abandon":
        do_abandon()
    elif action == "home":
        do_home()
    else:
        render_menu()
