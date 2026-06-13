"""The persistent pet state and the single source of truth (state.json).

Design notes
------------
* Hunger and mood decay with *real* wall-clock time. To avoid hammering the
  file every animation frame, the stored values are only "settled" (decay
  baked in, last_update advanced) when a real mutation happens — start /
  complete / abandon. For pure display we compute the decayed value live with
  `effective_stats` and never write.
* Concurrent writers (the SwiftBar plugin refreshing every 10s and the pet
  loop finishing a session) are serialized with an flock-based lock, and every
  write goes through a temp-file + atomic rename.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional, Tuple

from . import config, paths

SCHEMA_VERSION = 1


# --- time helpers -----------------------------------------------------------

def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def parse(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


# --- defaults ---------------------------------------------------------------

def _new_state() -> Dict[str, Any]:
    cfg = config.load()
    name = cfg.get("pet_name") or _seed_name()
    ts = iso(now())
    return {
        "version": SCHEMA_VERSION,
        "pet": {
            "name": name,
            "species": cfg.get("species", "cat"),
            "born": ts,
            "total_focus_min": 0,
            "stage": 0,
            "hunger": 100.0,
            "mood": 100.0,
            "last_update": ts,
        },
        "home": {"decorations": []},
        "session": None,
        "history": [],
    }


def _seed_name() -> str:
    # Deterministic-ish cute default; user can override in config.json.
    pool = ["Mochi", "Pixel", "Tofu", "Biscuit", "Sora", "Nori", "Pumpkin"]
    # Avoid Math.random style nondeterminism concerns; pick by birth minute.
    return pool[now().minute % len(pool)]


# --- load / save ------------------------------------------------------------

def load() -> Dict[str, Any]:
    try:
        with open(paths.STATE_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (FileNotFoundError, ValueError):
        return _new_state()
    # Forward-compatible merge against a fresh skeleton.
    base = _new_state()
    base.update({k: v for k, v in data.items() if k in base})
    base["pet"] = {**base["pet"], **data.get("pet", {})}
    base["home"] = {**base["home"], **data.get("home", {})}
    return base


def save(data: Dict[str, Any]) -> None:
    paths.ensure_data_dir()
    tmp = paths.STATE_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    tmp.replace(paths.STATE_PATH)


@contextlib.contextmanager
def locked():
    """Hold an exclusive lock for a read-modify-write cycle."""
    paths.ensure_data_dir()
    fd = open(paths.LOCK_PATH, "w")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        fd.close()


def mutate(fn: Callable[[Dict[str, Any]], None]) -> Dict[str, Any]:
    """Run `fn(state)` under lock and persist the result atomically."""
    with locked():
        data = load()
        fn(data)
        save(data)
        return data


# --- decay & derived values -------------------------------------------------

def effective_stats(data: Dict[str, Any], at: Optional[datetime] = None) -> Tuple[float, float]:
    """Current (hunger, mood) with decay applied live, without writing."""
    cfg = config.load()
    pet = data["pet"]
    at = at or now()
    last = parse(pet.get("last_update")) or at
    hours = max(0.0, (at - last).total_seconds() / 3600.0)
    hunger = _clamp(pet.get("hunger", 100.0) - cfg["decay_hunger_per_hour"] * hours)
    mood = _clamp(pet.get("mood", 100.0) - cfg["decay_mood_per_hour"] * hours)
    return hunger, mood


def settle(data: Dict[str, Any], at: Optional[datetime] = None) -> None:
    """Bake elapsed decay into the stored values and advance last_update.

    Call this at the start of any mutation so subsequent feed/penalty maths
    operate on the true current values.
    """
    at = at or now()
    hunger, mood = effective_stats(data, at)
    data["pet"]["hunger"] = hunger
    data["pet"]["mood"] = mood
    data["pet"]["last_update"] = iso(at)
