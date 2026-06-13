"""Start / complete / abandon a focus session — the shared business logic
used by both the SwiftBar plugin and the pet loop. All mutations go through
state.mutate (locked + atomic) and are idempotent w.r.t. the active session,
so a plugin "abandon" and the loop's own signal cleanup can't double-count.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional

from . import config, home, pet, state


def _clamp(v: float) -> float:
    return max(0.0, min(100.0, v))


def is_active(data: Dict[str, Any]) -> bool:
    return bool(data.get("session"))


def remaining_seconds(data: Dict[str, Any]) -> Optional[float]:
    sess = data.get("session")
    if not sess:
        return None
    start = state.parse(sess.get("start"))
    if not start:
        return None
    total = float(sess.get("target_min", 25)) * 60.0
    elapsed = (state.now() - start).total_seconds()
    return max(0.0, total - elapsed)


def elapsed_minutes(sess: Dict[str, Any]) -> int:
    start = state.parse(sess.get("start"))
    if not start:
        return 0
    mins = int((state.now() - start).total_seconds() // 60)
    return max(0, min(mins, int(sess.get("target_min", 25))))


def pid_alive(pid: Optional[int]) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def start() -> Dict[str, Any]:
    cfg = config.load()
    target = int(cfg.get("pomodoro_min", 25))

    def _fn(data: Dict[str, Any]) -> None:
        if data.get("session"):
            return  # already running; don't clobber
        data["session"] = {
            "start": state.iso(state.now()),
            "target_min": target,
            "pid": None,
        }

    return state.mutate(_fn)


def set_pid(pid: int) -> None:
    def _fn(data: Dict[str, Any]) -> None:
        if data.get("session"):
            data["session"]["pid"] = int(pid)

    state.mutate(_fn)


def complete(expected_start: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Finish the active session successfully. Returns a summary dict, or None
    if there was nothing to complete (already handled)."""
    result: Dict[str, Any] = {}

    def _fn(data: Dict[str, Any]) -> None:
        sess = data.get("session")
        if not sess:
            return
        if expected_start and sess.get("start") != expected_start:
            return
        state.settle(data)
        cfg = config.load()
        minutes = int(sess.get("target_min", 25))
        p = data["pet"]
        before_stage = p.get("stage", 0)
        p["total_focus_min"] = p.get("total_focus_min", 0) + minutes
        p["hunger"] = _clamp(p["hunger"] + cfg["feed_hunger"])
        p["mood"] = _clamp(p["mood"] + cfg["feed_mood"])
        p["stage"] = pet.stage_for(p["total_focus_min"])
        index = len(data["home"]["decorations"])
        deco = home.make_decoration(index, minutes, state.iso(state.now()))
        data["home"]["decorations"].append(deco)
        data["history"].append({
            "start": sess.get("start"),
            "end": state.iso(state.now()),
            "minutes": minutes,
            "completed": True,
        })
        data["session"] = None
        result.update({
            "minutes": minutes,
            "glyph": deco["glyph"],
            "leveled": p["stage"] > before_stage,
        })

    data = state.mutate(_fn)
    if not result:
        return None
    result["data"] = data
    return result


def abandon(expected_start: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Give up the active session. Returns the new state, or None if there was
    no matching active session."""
    acted = {"yes": False}

    def _fn(data: Dict[str, Any]) -> None:
        sess = data.get("session")
        if not sess:
            return
        if expected_start and sess.get("start") != expected_start:
            return
        state.settle(data)
        cfg = config.load()
        data["pet"]["mood"] = _clamp(data["pet"]["mood"] - cfg["abandon_mood_penalty"])
        data["history"].append({
            "start": sess.get("start"),
            "end": state.iso(state.now()),
            "minutes": elapsed_minutes(sess),
            "completed": False,
        })
        data["session"] = None
        acted["yes"] = True

    data = state.mutate(_fn)
    return data if acted["yes"] else None
