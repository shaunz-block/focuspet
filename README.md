# 🐶 FocusPet

A terminal ASCII pet that keeps you company during Pomodoro focus sessions,
controlled from the macOS menu bar via **SwiftBar**.

Start a focus session from the menu bar → a new iTerm window opens with your
pet living in its little home and a big countdown timer. Finish the full
Pomodoro and the pet gets fed and earns a new decoration for its home (and
levels up over time). Give up midway — close the window or hit **放弃** — and
you get nothing, while the pet grows a little hungrier and sadder.

It's a **persistent companion**: one pet that grows across days. Hunger and
mood decay with real time, so coming back to focus is how you take care of it.

## How it works

```
SwiftBar plugin  ⇄  ~/.config/swiftbar/focuspet/state.json  ⇄  iTerm pet loop
(focuspet.10s.py)        (pet · home · session · history)      (uv run focuspet-loop)
```

- **SwiftBar plugin** (`swiftbar/focuspet.10s.py`) — runs under the system
  Python 3.9, standard library only. Menu-bar item shows a single 🐶 (or 🐱)
  when idle and `🐶 18:42` while focusing. Dispatches the start / 放弃 / 查看小窝
  actions and launches the pet window via AppleScript.
- **state.json** — the single source of truth. Stat decay is computed live for
  display and only persisted on real mutations, so the file isn't hammered.
- **pet loop** (`focuspet-loop`) — the animation, run through `uv` so it uses
  the project's pinned interpreter.

## Requirements

- macOS with [SwiftBar](https://swiftbar.app) and [iTerm2](https://iterm2.com)
- [`uv`](https://docs.astral.sh/uv/)

## Install

```bash
cd ~/Developments/focuspet
uv run focuspet-init
```

`focuspet-init` will:

1. Record uv's absolute path into `config.json` (the menu-bar plugin runs with
   a minimal PATH and needs it).
2. `uv sync` to create the virtualenv.
3. Check for SwiftBar and iTerm.
4. Seed the runtime data dir and a fresh pet.
5. Symlink `swiftbar/focuspet.10s.py` into your SwiftBar plugin directory and
   ask SwiftBar to refresh.

Then click the 🐶 in the menu bar → **开始专注**.

To remove the menu-bar link (runtime data is kept):

```bash
uv run focuspet-init --uninstall
```

## Configuration

Edit `~/.config/swiftbar/focuspet/config.json`:

| key | default | meaning |
| --- | --- | --- |
| `pomodoro_min` | 25 | session length (minutes) |
| `decay_hunger_per_hour` | 2.0 | hunger lost per real hour |
| `decay_mood_per_hour` | 1.5 | mood lost per real hour |
| `feed_hunger` / `feed_mood` | 40 / 30 | restored on a completed session |
| `abandon_mood_penalty` | 10 | mood lost when giving up |
| `species` | `dog` | `dog` or `cat` |
| `pet_name` | (auto) | your pet's name |

## Growth

Lifetime focused minutes unlock stages: 幼崽 → 少年 (75 min) → 成年 (200 min)
→ 元老 (450 min). Each completed Pomodoro adds one decoration to the home, with
a rare piece every 4th completion.

## Dev / try it without the menu bar

```bash
uv run focuspet-loop   # run a session in the current terminal
uv run focuspet-home   # print a snapshot of the pet's home
```

See [AGENTS.md](AGENTS.md) for the architecture and the constraints to respect
when changing the code.
