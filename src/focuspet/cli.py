"""Small CLI entry points. `focuspet-home` prints a static snapshot of the
pet's home (used by the menu-bar "查看小窝" action)."""
from __future__ import annotations

from . import home, pet, render, state


def show_home() -> None:
    data = state.load()
    p = data["pet"]
    hunger, mood = state.effective_stats(data)

    lines = ["", "  " + render.header(data), ""]
    art = pet.art(p.get("species", "cat"), p.get("stage", 0), mood, frame=0)
    lines += home.render_room(art, frame=0)
    lines += [""]
    lines += render.stat_lines(data)

    nxt = pet.next_stage_at(p.get("stage", 0))
    if nxt is not None:
        need = max(0, nxt - p.get("total_focus_min", 0))
        lines.append("  距离下一阶段还需专注 %d 分钟（累计 %d 分钟）" % (need, p.get("total_focus_min", 0)))
    else:
        lines.append("  已是最高阶段，累计专注 %d 分钟。" % p.get("total_focus_min", 0))

    completed = sum(1 for h in data.get("history", []) if h.get("completed"))
    lines += ["", "  完整专注次数：%d" % completed, "", "  %s 的小窝：" % p.get("name", "")]
    lines += home.render_shelf(data["home"]["decorations"])
    lines += [""]
    print("\n".join(lines))
