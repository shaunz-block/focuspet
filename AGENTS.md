# AGENTS.md

Guidance for AI agents (and humans) working on FocusPet. Read this before
changing code — a few non-obvious constraints will bite you otherwise.

## What this is

A macOS menu-bar Pomodoro companion. SwiftBar renders a menu-bar item; clicking
**开始专注** starts a fixed-length focus session and opens an iTerm window where
an ASCII pet animates next to a big countdown. Completing the session feeds the
pet and decorates its home; giving up costs mood. The pet is persistent and its
hunger/mood decay with real wall-clock time.

## The three processes and the contract between them

```
SwiftBar plugin            ~/.config/swiftbar/focuspet/        iTerm pet loop
swiftbar/focuspet.10s.py ─► state.json  (single source of truth) ◄─ focuspet-loop
  (system python 3.9)        config.json                            (uv / py3.12)
```

* The plugin and the loop never talk directly — they coordinate only through
  `state.json`, guarded by an flock + atomic temp-rename (`state.locked` /
  `state.mutate`).
* The plugin signals the loop with `SIGTERM` (menu "放弃") / `SIGHUP` (window
  closed); the loop's handlers turn those into an `abandon`.

## Hard constraints — do not break these

1. **The plugin import chain must stay Python 3.9-compatible and stdlib-only.**
   SwiftBar runs `swiftbar/focuspet.10s.py` with `/usr/bin/python3` (3.9.6 on
   the dev machine). Every module reachable from `focuspet.plugin`
   (`plugin → render → home/pet/state → session → config/paths/launcher`) is
   imported under 3.9. So:
   - no `match`, no `X | Y` runtime unions, no 3.10+ syntax;
   - `from __future__ import annotations` at the top of every module;
   - **no third-party dependencies** anywhere in that chain (the project has
     zero runtime deps on purpose). The pet loop runs under uv's 3.12 but
     shares these modules, so keep the whole package 3.9-safe.

2. **The menu-bar plugin must be fast and side-effect-light.** It re-runs every
   10s. Rendering only *reads* state (decay is computed live via
   `state.effective_stats`, never written). Decay is baked in (`state.settle`)
   **only** inside real mutations (start/complete/abandon).

3. **Mutations must be idempotent w.r.t. the active session.** `complete` and
   `abandon` both check the session still exists and (optionally) that its
   `start` matches `expected_start`, because the plugin's "放弃" and the loop's
   own signal cleanup can race. Preserve this.

4. **`uv` path.** The plugin's PATH is minimal, so `uv` is not discoverable
   there. `focuspet-init` writes uv's absolute path into `config.json`;
   `launcher.resolve_uv()` reads it. Don't assume `uv` is on PATH at launch.

5. **Runtime data never lives in the repo.** It's under
   `~/.config/swiftbar/focuspet/`. The repo is code only.

## Module map (`src/focuspet/`)

| module | responsibility |
| --- | --- |
| `paths.py` | repo root (from `__file__`) + data/config/state/lock paths |
| `config.py` | `config.json` load/save, `DEFAULTS` |
| `state.py` | state.json model, decay (`effective_stats`/`settle`), lock, `mutate` |
| `pet.py` | ASCII art per species/stage, blink frames, mood faces, stage thresholds |
| `home.py` | decoration pools + `pick_glyph`, the room canvas + shelf |
| `render.py` | big timer digits, stat bars, focus/celebrate/abandon frames |
| `session.py` | start / complete / abandon / remaining / pid liveness |
| `launcher.py` | open iTerm running a uv entry point (AppleScript via osascript) |
| `plugin.py` | SwiftBar menu render + click-action dispatch |
| `petloop.py` | the animation loop run inside iTerm |
| `cli.py` | `focuspet-home` snapshot |
| `init.py` | installer: env checks, uv path, `uv sync`, seed data, symlink |
| `swiftbar/focuspet.10s.py` | SwiftBar entry; adds `src` to path, calls `plugin.main` |

Entry points (`pyproject.toml`): `focuspet-init`, `focuspet-loop`,
`focuspet-home`.

## Testing without the menu bar / without touching your real pet

Override `HOME` so state/config land in a throwaway dir:

```bash
# plugin render exactly as SwiftBar runs it (py3.9):
HOME=/tmp/fp /usr/bin/python3 swiftbar/focuspet.10s.py

# home snapshot / a session in the current terminal:
HOME=/tmp/fp uv run focuspet-home
HOME=/tmp/fp uv run focuspet-loop
```

To exercise `complete()` without waiting 25 min, start a session then backdate
`state.json`'s `session.start` and call `session.complete(start)` — see the
pattern used during development.

## Gotchas

- Emoji are two cells wide and will break the ASCII room box; keep decorations
  on the *shelf* (outside the box) and the pet itself ASCII.
- The pet loop uses raw ANSI (`\033[H`, `\033[?25l`); always restore the cursor
  in a `finally`.
- `uv.lock` is intentionally **not** committed; `pyproject.toml` (zero deps) is
  enough to reproduce.
