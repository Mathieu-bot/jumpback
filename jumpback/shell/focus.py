"""Go to an already open session (spec C5): terminal tools first, then the desktop, else say where it is."""
from __future__ import annotations

import json
import shutil
from typing import Mapping

from . import launcher
from .processes import ancestors


def _environ(pid: int) -> dict[str, str]:
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            pairs = f.read().split(b"\0")
    except OSError:
        return {}
    return dict(p.decode(errors="replace").split("=", 1) for p in pairs if b"=" in p)


def wmctrl_window(listing: str, pids: list[int]) -> str | None:
    """Pick the window of the closest ancestor process from `wmctrl -lp` output."""
    windows: dict[int, str] = {}
    for line in listing.splitlines():
        parts = line.split(None, 3)
        if len(parts) >= 3 and parts[2].isdigit():
            windows.setdefault(int(parts[2]), parts[0])
    return next((windows[p] for p in pids if p in windows), None)


def sway_con(tree: dict, pids: list[int]) -> int | None:
    found: dict[int, int] = {}
    stack = [tree]
    while stack:
        node = stack.pop()
        if isinstance(node.get("pid"), int):
            found.setdefault(node["pid"], node["id"])
        stack += node.get("nodes", []) + node.get("floating_nodes", [])
    return next((found[p] for p in pids if p in found), None)


def hypr_address(clients: list, pids: list[int]) -> str | None:
    found = {c.get("pid"): c.get("address") for c in clients if isinstance(c, dict)}
    return next((found[p] for p in pids if p in found), None)


def focus(pid: int, env: Mapping[str, str]) -> str | None:
    """Try each way to reach the session's window. Returns the method that worked, None if none did."""
    chain = ancestors(pid)
    child_env = _environ(pid)
    if child_env.get("KITTY_LISTEN_ON") and shutil.which("kitty"):
        if launcher.capture(["kitty", "@", "--to", child_env["KITTY_LISTEN_ON"], "focus-window", "--match", f"pid:{pid}"]) is not None:
            return "kitty"
    if child_env.get("WEZTERM_PANE", "").isdigit() and shutil.which("wezterm"):
        if launcher.capture(["wezterm", "cli", "activate-pane", "--pane-id", child_env["WEZTERM_PANE"]]) is not None:
            return "wezterm"
    if env.get("SWAYSOCK") and shutil.which("swaymsg"):
        tree = launcher.capture(["swaymsg", "-t", "get_tree"])
        con = sway_con(json.loads(tree), chain) if tree else None
        if con is not None and launcher.capture(["swaymsg", f"[con_id={con}]", "focus"]) is not None:
            return "sway"
    if env.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        clients = launcher.capture(["hyprctl", "clients", "-j"])
        address = hypr_address(json.loads(clients), chain) if clients else None
        if address and launcher.capture(["hyprctl", "dispatch", "focuswindow", f"address:{address}"]) is not None:
            return "hyprland"
    if env.get("DISPLAY") and env.get("XDG_SESSION_TYPE", "x11") == "x11" and shutil.which("wmctrl"):
        listing = launcher.capture(["wmctrl", "-lp"])
        window = wmctrl_window(listing, chain) if listing else None
        if window and launcher.capture(["wmctrl", "-ia", window]) is not None:
            return "x11"
    return None


def terminal_name(pid: int) -> str | None:
    """The program that holds the session, for the "open in X" message (a terminal, tmux, an editor...)."""
    for p in ancestors(pid)[1:]:
        try:
            with open(f"/proc/{p}/comm") as f:
                name = f.read().strip()
        except OSError:
            continue
        if name not in ("sh", "bash", "zsh", "fish", "dash", "node", "claude") and not name.startswith("python"):
            return name
    return None
