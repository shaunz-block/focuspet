"""The pet's little home: the decoration pools and the room canvas.

Each completed Pomodoro adds one decoration. Decorations are deterministic by
their index (so a given session always yields the same item), with a rare
piece every 4th completion. Emoji are kept *outside* the ASCII room box
(emoji render two cells wide and would break box alignment); the pet itself
is ASCII so the room interior stays aligned.
"""
from __future__ import annotations

from typing import Any, Dict, List

FURNITURE = ["🪴", "🪟", "🕯️", "📚", "🧺", "🛏️", "🖼️", "🪑"]
TOYS = ["🧶", "🪀", "🎀", "🪶", "🔔"]
FOOD = ["🐟", "🥛", "🍗", "🍤", "🍪"]
RARE = ["🏆", "💎", "🌟", "👑", "🎆"]

_COMMON = FURNITURE + TOYS + FOOD


def pick_glyph(index: int) -> str:
    """Decoration glyph for the `index`-th decoration (0-based)."""
    if index % 4 == 3:  # every 4th piece is a rare reward
        return RARE[(index // 4) % len(RARE)]
    return _COMMON[index % len(_COMMON)]


def make_decoration(index: int, minutes: int, ts: str) -> Dict[str, Any]:
    return {"glyph": pick_glyph(index), "minutes": minutes, "ts": ts}


def _center(s: str, width: int) -> str:
    if len(s) >= width:
        return s[:width]
    pad = width - len(s)
    left = pad // 2
    return " " * left + s + " " * (pad - left)


def render_room(pet_lines: List[str], frame: int = 0) -> List[str]:
    """The ASCII room with the pet standing on the floor."""
    width = 28
    height = 6
    interior = [""] * height
    interior[0] = "·  ✦   ·   ✦  ·" if frame == 0 else "  ✦   ·   ✦   ·"
    start = max(0, height - len(pet_lines))
    for i, line in enumerate(pet_lines[: height - start]):
        interior[start + i] = line
    out = [" ╭" + "─" * width + "╮"]
    for row in interior:
        out.append(" │" + _center(row, width) + "│")
    out.append(" ╰" + "─" * width + "╯")
    return out


def render_shelf(decorations: List[Dict[str, Any]], per_row: int = 10) -> List[str]:
    glyphs = [d.get("glyph", "?") for d in decorations]
    if not glyphs:
        return ["  (空荡荡的小窝 — 完成一次专注来添置第一件家当吧)"]
    rows = []
    for i in range(0, len(glyphs), per_row):
        rows.append("  " + " ".join(glyphs[i : i + per_row]))
    return rows
