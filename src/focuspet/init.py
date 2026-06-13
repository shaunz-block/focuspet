"""`focuspet-init` — one-shot installer / linker.

Checks the environment (uv, SwiftBar, iTerm), records uv's absolute path in
config.json, creates the venv with `uv sync`, seeds the runtime data dir, and
symlinks the SwiftBar plugin into the user's plugin directory. Re-runnable and
idempotent; `--uninstall` removes the symlink.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import config, launcher, paths, state

PLUGIN_FILENAME = "focuspet.10s.py"
SWIFTBAR_BUNDLE = "com.ameba.SwiftBar"


def _ok(msg: str) -> None:
    print("  \033[32m✓\033[0m " + msg)


def _warn(msg: str) -> None:
    print("  \033[33m⚠\033[0m " + msg)


def _info(msg: str) -> None:
    print("  • " + msg)


def _plugin_source() -> Path:
    return paths.REPO_ROOT / "swiftbar" / PLUGIN_FILENAME


def _plugin_dir() -> Path:
    try:
        out = subprocess.check_output(
            ["defaults", "read", SWIFTBAR_BUNDLE, "PluginDirectory"],
            stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception:
        out = ""
    if out:
        return Path(os.path.expanduser(out))
    return Path(os.path.expanduser("~/.config/swiftbar/plugins"))


def _record_uv() -> str:
    uv = launcher.resolve_uv()
    cfg = config.load()
    cfg["uv_path"] = uv
    config.save(cfg)
    return uv


def _uv_sync(uv: str) -> None:
    try:
        res = subprocess.run([uv, "sync"], cwd=str(paths.REPO_ROOT))
        if res.returncode == 0:
            _ok("uv sync 完成（虚拟环境就绪）")
        else:
            _warn("uv sync 返回非零，稍后可手动在 repo 里运行 `uv sync`")
    except FileNotFoundError:
        _warn("找不到 uv，可在 https://docs.astral.sh/uv/ 安装后重试")


def _link_plugin() -> None:
    src = _plugin_source()
    if not src.exists():
        _warn("插件源文件不存在：%s" % src)
        return
    os.chmod(src, 0o755)
    pdir = _plugin_dir()
    pdir.mkdir(parents=True, exist_ok=True)
    link = pdir / PLUGIN_FILENAME

    if link.is_symlink():
        if os.path.realpath(link) == os.path.realpath(src):
            _ok("插件已链接：%s" % link)
            return
        link.unlink()
    elif link.exists():
        backup = link.with_suffix(link.suffix + ".bak")
        link.replace(backup)
        _warn("已存在同名文件，备份为 %s" % backup)

    os.symlink(src, link)
    _ok("插件已链接：%s → %s" % (link, src))


def _unlink_plugin() -> None:
    link = _plugin_dir() / PLUGIN_FILENAME
    if link.is_symlink() or link.exists():
        link.unlink()
        _ok("已移除插件链接：%s" % link)
    else:
        _info("没有发现插件链接，无需移除。")


def _check_swiftbar() -> bool:
    if os.path.exists("/Applications/SwiftBar.app"):
        _ok("检测到 SwiftBar")
        return True
    _warn("未检测到 SwiftBar.app（可用 `brew install --cask swiftbar` 安装）")
    return False


def _check_iterm() -> None:
    if os.path.exists("/Applications/iTerm.app"):
        _ok("检测到 iTerm")
    else:
        _warn("未检测到 iTerm.app —— 宠物窗口依赖 iTerm，请先安装")


def _seed_runtime() -> None:
    paths.ensure_data_dir()
    if not paths.STATE_PATH.exists():
        state.save(state.load())  # writes a fresh pet
        _ok("已初始化宠物状态：%s" % paths.STATE_PATH)
    else:
        _info("已存在宠物状态，保留不动：%s" % paths.STATE_PATH)


def _refresh_swiftbar() -> None:
    subprocess.run(["open", "-g", "swiftbar://refreshallplugins"], check=False)


def main() -> None:
    parser = argparse.ArgumentParser(prog="focuspet-init", description="Install / link FocusPet into SwiftBar")
    parser.add_argument("--uninstall", action="store_true", help="remove the SwiftBar plugin symlink")
    args = parser.parse_args()

    print("\nFocusPet — 安装程序\n" + "=" * 28)
    print("repo: %s" % paths.REPO_ROOT)

    if args.uninstall:
        _unlink_plugin()
        print("\n已卸载链接。运行时数据仍保留在 %s\n" % paths.DATA_DIR)
        return

    uv = _record_uv()
    _ok("uv 路径：%s" % uv)
    _uv_sync(uv)
    swiftbar_ok = _check_swiftbar()
    _check_iterm()
    _seed_runtime()
    _link_plugin()
    if swiftbar_ok:
        _refresh_swiftbar()
        _ok("已请求 SwiftBar 刷新插件")

    print("\n完成！点击菜单栏的 🐱 → 「开始专注」即可。")
    print("调节番茄时长/衰减速率/宠物名字：编辑 %s\n" % paths.CONFIG_PATH)


if __name__ == "__main__":
    sys.exit(main())
