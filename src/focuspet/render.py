"""Screen composition for the pet loop: big timer digits, stat bars, and the
full focus / celebration / abandon frames. Functions return a list of lines;
the caller handles clearing and printing.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from . import home, pet, state

_BIG = {
    "0": ["████", "█  █", "█  █", "█  █", "████"],
    "1": ["  █ ", "  █ ", "  █ ", "  █ ", "  █ "],
    "2": ["████", "   █", "████", "█   ", "████"],
    "3": ["████", "   █", "████", "   █", "████"],
    "4": ["█  █", "█  █", "████", "   █", "   █"],
    "5": ["████", "█   ", "████", "   █", "████"],
    "6": ["████", "█   ", "████", "█  █", "████"],
    "7": ["████", "   █", "  █ ", "  █ ", "  █ "],
    "8": ["████", "█  █", "████", "█  █", "████"],
    "9": ["████", "█  █", "████", "   █", "████"],
    ":": ["    ", " ██ ", "    ", " ██ ", "    "],
}


def mmss(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return "%02d:%02d" % (seconds // 60, seconds % 60)


def big_time(seconds: float) -> List[str]:
    text = mmss(seconds)
    rows = ["", "", "", "", ""]
    for ch in text:
        glyph = _BIG.get(ch, _BIG[":"])
        for r in range(5):
            rows[r] += glyph[r] + " "
    return rows


def bar(value: float, width: int = 10) -> str:
    filled = int(round((value / 100.0) * width))
    filled = max(0, min(width, filled))
    return "█" * filled + "░" * (width - filled)


def _age_days(born: str) -> int:
    b = state.parse(born)
    if not b:
        return 0
    return max(0, (state.now() - b).days)


def header(data: Dict[str, Any]) -> str:
    p = data["pet"]
    icon = "🐱" if p.get("species") == "cat" else "🐶"
    return "%s %s · %s · 已陪伴 %d 天" % (
        icon,
        p.get("name", "?"),
        pet.stage_label(p.get("stage", 0)),
        _age_days(p.get("born", "")),
    )


def stat_lines(data: Dict[str, Any]) -> List[str]:
    hunger, mood = state.effective_stats(data)
    return [
        "  饱食 %s %3d" % (bar(hunger), int(round(hunger))),
        "  心情 %s %3d" % (bar(mood), int(round(mood))),
    ]


def _pet_block(data: Dict[str, Any], frame: int, sad: bool = False) -> List[str]:
    p = data["pet"]
    _hunger, mood = state.effective_stats(data)
    lines = pet.art(p.get("species", "cat"), p.get("stage", 0), mood, frame, sad)
    return home.render_room(lines, frame)


def focus_frame(data: Dict[str, Any], remaining: float, frame: int) -> List[str]:
    out = ["", "  " + header(data), ""]
    out += _pet_block(data, frame)
    out += [""]
    out += stat_lines(data)
    out += [""]
    for row in big_time(remaining):
        out.append("   " + row)
    out += ["", "  保持专注 — 关闭此窗口或在菜单栏点「放弃」会中断本次。"]
    return out


def celebrate_frame(data: Dict[str, Any], minutes: int, new_glyph: str, leveled: bool, frame: int) -> List[str]:
    out = ["", "  " + header(data), ""]
    out += _pet_block(data, frame)
    out += [""]
    out += stat_lines(data)
    out += [
        "",
        "  🎉 完成 %d 分钟专注！小窝新增了一件： %s" % (minutes, new_glyph),
    ]
    if leveled:
        out.append("  ✨ %s 成长了，进入「%s」阶段！" % (data["pet"]["name"], pet.stage_label(data["pet"]["stage"])))
    out += ["", "  这是 %s 的小窝：" % data["pet"]["name"]]
    out += home.render_shelf(data["home"]["decorations"])
    out += ["", "  按 Ctrl-C 关闭窗口。"]
    return out


def abandon_frame(data: Dict[str, Any]) -> List[str]:
    out = ["", "  " + header(data), ""]
    out += _pet_block(data, 0, sad=True)
    out += [""]
    out += stat_lines(data)
    out += [
        "",
        "  💤 本次专注中断了，没有获得新装饰。",
        "  %s 有点失落 — 下次陪它专注完整的一程吧。" % data["pet"]["name"],
        "",
    ]
    return out
