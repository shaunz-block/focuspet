"""ASCII art for the pet: growth stages, blink frames, and mood-driven faces.

A pet is drawn from a per-(species, stage) template with two placeholders:
{E} for the eyes (chosen by mood / blink frame / sad state) and {N} for the
nose. Lines may have different widths; the renderer centers each line, so the
templates don't need to be padded to a common width.
"""
from __future__ import annotations

from typing import List

# Cumulative lifetime focus-minutes needed to reach each stage.
STAGES = [
    (0, "幼崽"),
    (75, "少年"),
    (200, "成年"),
    (450, "元老"),
]

NOSE = "ω"

_TEMPLATES = {
    "cat": [
        [r" /\_/\ ", r"( {E} )", r" > {N} < "],
        [r"  /\_/\ ", r" ( {E} )", r" (\")_(\")"],
        [r"   /\_/\ ", r"  ( {E} )", r" o(\")_(\")o"],
        [r"  * /\_/\ *", r"   ( {E} )", r"  o(\")_(\")o"],
    ],
    "dog": [
        [r" |\_/| ", r"( {E} )", r" ( {N} ) "],
        [r"  |\_/| ", r" ( {E} )", r" ( {N} ) ", r"  ^^ ^^ "],
        [r"   |\_/| ", r"  ( {E} )", r" U( {N} )U", r"   ^^ ^^ "],
        [r"  * |\_/| *", r"   ( {E} )", r"  U( {N} )U", r"    ^^ ^^ "],
    ],
}


def stage_for(total_focus_min: float) -> int:
    stage = 0
    for i, (threshold, _label) in enumerate(STAGES):
        if total_focus_min >= threshold:
            stage = i
    return stage


def stage_label(stage: int) -> str:
    stage = max(0, min(stage, len(STAGES) - 1))
    return STAGES[stage][1]


def next_stage_at(stage: int):
    """Cumulative minutes needed for the next stage, or None if maxed."""
    if stage + 1 < len(STAGES):
        return STAGES[stage + 1][0]
    return None


def _eyes(mood: float, frame: int, sad: bool) -> str:
    if sad:
        return "T_T"
    if mood < 30:
        return "._." if frame == 0 else "-_-"
    if mood >= 70:
        return "o_o" if frame == 0 else "^_^"
    return "o_o" if frame == 0 else "-_-"


def art(species: str, stage: int, mood: float, frame: int = 0, sad: bool = False) -> List[str]:
    species = species if species in _TEMPLATES else "cat"
    stage = max(0, min(stage, len(_TEMPLATES[species]) - 1))
    eyes = _eyes(mood, frame, sad)
    lines = []
    for line in _TEMPLATES[species][stage]:
        lines.append(line.replace("{E}", eyes).replace("{N}", NOSE))
    return lines
