"""Writes our own folders and the export chosen by the user, always atomically (spec R1, A18).
The pid file (instance.py) and the search cache (index.py) are the only other writes; a test checks it."""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from .. import APP_ID

SETTINGS_DEFAULTS: dict[str, Any] = {
    "terminal": None,          # desktop id of the last terminal used (A1)
    "lang": None,              # None = follow the system
    "theme": "system",         # "system", "light", "dark"
    "notifications": False,    # C16, off by default
    "extra_configs": [],       # configurations added by hand (C1)
    "finder_width": None,      # session list width in px; None = the default layout
    "show_tools": True,        # the reader lists tool calls (subagents are always shown)
    "show_thinking": True,     # the reader lists thinking blocks
}
SETTINGS_TYPES = {"terminal": (str, type(None)), "lang": (str, type(None)), "theme": (str,), "notifications": (bool,),
                  "extra_configs": (list,), "finder_width": (int, type(None)),
                  "show_tools": (bool,), "show_thinking": (bool,)}
FINDER_WIDTH = (240, 640)
THEMES = ("system", "light", "dark")


@dataclass(frozen=True, slots=True)
class AppDirs:
    cache: str
    config: str
    data: str
    runtime: str


def app_dirs(env: Mapping[str, str], home: str) -> AppDirs:
    def xdg(name: str, fallback: str) -> str:
        return os.path.join(env.get(name) or os.path.join(home, fallback), APP_ID)
    runtime = env.get("XDG_RUNTIME_DIR") or os.path.join(tempfile.gettempdir(), f"{APP_ID}-{os.getuid()}")
    return AppDirs(xdg("XDG_CACHE_HOME", ".cache"), xdg("XDG_CONFIG_HOME", ".config"),
                   xdg("XDG_DATA_HOME", ".local/share"), runtime)


def load_json(path: str) -> dict:
    try:
        with open(path, "rb") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_json(path: str, value: dict) -> None:
    """Atomic: a crash leaves either the old file or the new one, never half of one."""
    write_text(path, json.dumps(value, ensure_ascii=False, indent=1))


def write_text(path: str, text: str) -> None:
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def is_inside(path: str, folders: Iterable[str]) -> bool:
    real = os.path.realpath(path)
    for folder in folders:
        root = os.path.realpath(folder)
        if real == root or real.startswith(root + os.sep):
            return True
    return False


def write_export(path: str, text: str, configs: Iterable[str]) -> bool:
    """R1: never write under a Claude Code configuration, even when the user picks such a path."""
    configs = list(configs)
    projects = [os.path.join(c, "projects") for c in configs]
    if is_inside(path, configs) or is_inside(path, projects):
        return False
    write_text(path, text)
    return True


def load_settings(path: str) -> dict:
    stored = load_json(path)
    out = dict(SETTINGS_DEFAULTS)
    for key, value in stored.items():
        if key in SETTINGS_TYPES and isinstance(value, SETTINGS_TYPES[key]):
            out[key] = value
    if out["theme"] not in THEMES:
        out["theme"] = "system"
    out["extra_configs"] = [c for c in out["extra_configs"] if isinstance(c, str)]
    if not valid_setting("finder_width", out["finder_width"]):
        out["finder_width"] = None
    return out


def valid_setting(key: str, value: Any) -> bool:
    if key not in SETTINGS_TYPES or not isinstance(value, SETTINGS_TYPES[key]):
        return False
    if key == "theme":
        return value in THEMES
    if key == "lang":
        return value in (None, "en", "fr")
    if key == "finder_width":
        return value is None or (type(value) is int and FINDER_WIDTH[0] <= value <= FINDER_WIDTH[1])   # bool is an int
    if key == "extra_configs":
        return all(isinstance(c, str) for c in value)
    return True


def load_userdata(path: str) -> dict:
    data = load_json(path)
    favorites = [s for s in data.get("favorites", []) if isinstance(s, str)] if isinstance(data.get("favorites"), list) else []
    notes = {k: v for k, v in data.get("notes", {}).items() if isinstance(k, str) and isinstance(v, str)} \
        if isinstance(data.get("notes"), dict) else {}
    return {"favorites": favorites, "notes": notes}


# ---------- menu entry (freedesktop) ----------

def _exec_arg(arg: str) -> str:
    """Desktop Entry Exec quoting: reserved characters need double quotes, with " ` $ \\ escaped inside."""
    arg = arg.replace("%", "%%")
    if arg and not any(c in arg for c in ' \t\n"\'\\><~|&;$*?#()`'):
        return arg
    return '"' + "".join("\\" + c if c in '"`$\\' else c for c in arg) + '"'


def install_desktop_entry(data_home: str, argv: list[str], icon_svg: str) -> str:
    """Put the app in the applications menu so it starts without a terminal. Returns the entry's path."""
    write_text(os.path.join(data_home, "icons", "hicolor", "scalable", "apps", f"{APP_ID}.svg"), icon_svg)
    # The key's value is itself an escaped string: every backslash of the Exec quoting is doubled.
    exec_line = " ".join(_exec_arg(a) for a in argv).replace("\\", "\\\\")
    path = os.path.join(data_home, "applications", f"{APP_ID}.desktop")
    write_text(path, "\n".join([
        "[Desktop Entry]", "Type=Application", "Name=Jumpback",
        "GenericName=Claude Code history", "GenericName[fr]=Historique Claude Code",
        "Comment=Find, reread and resume your Claude Code sessions",
        "Comment[fr]=Retrouver, relire et reprendre tes sessions Claude Code",
        f"Exec={exec_line}", f"Icon={APP_ID}", "Terminal=false", "StartupNotify=false", f"StartupWMClass={APP_ID}",
        "Categories=Development;", "Keywords=claude;history;session;resume;historique;reprendre;", ""]))
    return path
