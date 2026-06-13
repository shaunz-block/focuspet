#!/usr/bin/env python3
# <xbar.title>FocusPet</xbar.title>
# <xbar.version>v0.1</xbar.version>
# <xbar.author>shaun</xbar.author>
# <xbar.desc>A terminal ASCII pet that keeps you company during Pomodoro focus.</xbar.desc>
# <xbar.dependencies>python3</xbar.dependencies>
# <swiftbar.hideAbout>true</swiftbar.hideAbout>
# <swiftbar.hideRunInTerminal>true</swiftbar.hideRunInTerminal>
# <swiftbar.hideLastUpdated>true</swiftbar.hideLastUpdated>
# <swiftbar.hideDisablePlugin>true</swiftbar.hideDisablePlugin>
"""SwiftBar entry point. This file is symlinked into the SwiftBar plugin
directory by `focuspet-init`; it runs under the system Python 3.9 and only
adds the repo's `src` to sys.path before delegating to focuspet.plugin.

Path resolution goes through the symlink (Path.resolve), so the repo can live
anywhere — the link just needs to point here.
"""
import sys
from pathlib import Path

_here = Path(__file__).resolve()           # .../repo/swiftbar/focuspet.10s.py
sys.path.insert(0, str(_here.parent.parent / "src"))

from focuspet import plugin  # noqa: E402

plugin.main()
