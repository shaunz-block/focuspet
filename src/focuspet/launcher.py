"""Open a fresh iTerm window running one of the project's uv entry points.

The SwiftBar plugin runs under the system Python with a minimal PATH, so we
can't rely on `uv` being discoverable there — `focuspet-init` records uv's
absolute path in config.json and we use that here.
"""
from __future__ import annotations

import shutil
import subprocess
from typing import List

from . import config, paths


def resolve_uv() -> str:
    cfg_path = config.get("uv_path")
    if cfg_path and cfg_path != "uv":
        return cfg_path
    found = shutil.which("uv")
    if found:
        return found
    for cand in ("~/.local/bin/uv", "/opt/homebrew/bin/uv", "/usr/local/bin/uv"):
        import os
        p = os.path.expanduser(cand)
        if os.path.exists(p):
            return p
    return "uv"


def _osascript(script: str) -> None:
    args: List[str] = ["osascript"]
    for line in script.strip().splitlines():
        args += ["-e", line.strip()]
    subprocess.run(args, check=False)


def _open_iterm(command: str) -> None:
    # command must not contain double quotes (AppleScript string delimiter).
    script = (
        'tell application "iTerm"\n'
        "  activate\n"
        "  create window with default profile\n"
        "  tell current session of current window\n"
        '    write text "%s"\n'
        "  end tell\n"
        "end tell\n"
    ) % command
    _osascript(script)


def _run_entry(entry: str, exec_shell: bool) -> None:
    uv = resolve_uv()
    repo = str(paths.REPO_ROOT)
    run = "exec " if exec_shell else ""
    cmd = "cd '%s' && clear && %s'%s' run --quiet %s" % (repo, run, uv, entry)
    _open_iterm(cmd)


def open_loop() -> None:
    """Open the focus pet animation in a new iTerm window."""
    _run_entry("focuspet-loop", exec_shell=True)


def open_home() -> None:
    """Open a read-only snapshot of the pet's home in a new iTerm window."""
    _run_entry("focuspet-home", exec_shell=False)
