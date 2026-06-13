"""Filesystem locations used across the project.

Runtime data lives under ~/.config/swiftbar/focuspet (next to the user's
existing SwiftBar config), never inside the repo. REPO_ROOT is derived from
this file's real location, so it stays correct even when the SwiftBar plugin
is reached through a symlink.
"""
from __future__ import annotations

import os
from pathlib import Path

# .../repo/src/focuspet/paths.py -> parents[2] == repo root
REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"

DATA_DIR = Path(os.path.expanduser("~/.config/swiftbar/focuspet"))
CONFIG_PATH = DATA_DIR / "config.json"
STATE_PATH = DATA_DIR / "state.json"
LOCK_PATH = DATA_DIR / ".lock"


def ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR
