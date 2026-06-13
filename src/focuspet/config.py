"""User-tunable configuration, persisted as config.json.

All knobs the user might want to change live here (Pomodoro length, decay
rates, the pet's species and name, and the absolute path to `uv` discovered
at init time). Missing keys fall back to DEFAULTS, so old config files keep
working when new options are added.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from . import paths

DEFAULTS: Dict[str, Any] = {
    # Pomodoro
    "pomodoro_min": 25,
    # Real-time decay (points per hour) applied to a persistent pet
    "decay_hunger_per_hour": 2.0,
    "decay_mood_per_hour": 1.5,
    # Reward of completing one full Pomodoro
    "feed_hunger": 40.0,
    "feed_mood": 30.0,
    # Penalty for giving up a session midway
    "abandon_mood_penalty": 10.0,
    # Pet identity (species: "dog" or "cat"; name auto-seeded if empty)
    "species": "dog",
    "pet_name": "",
    # Absolute path to the uv binary, filled in by `focuspet-init`
    "uv_path": "uv",
}


def load() -> Dict[str, Any]:
    cfg = dict(DEFAULTS)
    try:
        with open(paths.CONFIG_PATH, "r", encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    except (FileNotFoundError, ValueError):
        pass
    return cfg


def save(cfg: Dict[str, Any]) -> None:
    paths.ensure_data_dir()
    tmp = paths.CONFIG_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)
    tmp.replace(paths.CONFIG_PATH)


def get(key: str) -> Any:
    return load().get(key, DEFAULTS.get(key))
