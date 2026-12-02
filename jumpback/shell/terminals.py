"""Installed terminals, read from freedesktop .desktop files (spec C4)."""
from __future__ import annotations

import configparser
import glob
import os
import shlex
import shutil
from typing import Mapping

from ..core.terminal_syntax import SYNTAX, Terminal


def _app_dirs(env: Mapping[str, str], home: str) -> list[str]:
    data_home = env.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    data_dirs = (env.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    return [os.path.join(d, "applications") for d in [data_home, *data_dirs] if d]


def _exec_tokens(line: str) -> tuple[str, ...]:
    try:
        tokens = shlex.split(line)
    except ValueError:
        return ()
    return tuple(t.replace("%%", "%") for t in tokens if not (len(t) == 2 and t[0] == "%"))


def _binary(tokens: tuple[str, ...]) -> str | None:
    rest = list(tokens)
    if rest and os.path.basename(rest[0]) == "env":
        rest = rest[1:]
        while rest and "=" in rest[0]:
            rest = rest[1:]
    return rest[0] if rest else None


def installed_terminals(env: Mapping[str, str], home: str) -> list[Terminal]:
    found: dict[str, Terminal] = {}
    for folder in _app_dirs(env, home):
        for path in sorted(glob.glob(os.path.join(folder, "**", "*.desktop"), recursive=True)):
            desktop_id = os.path.relpath(path, folder).replace(os.sep, "-")
            parser = configparser.RawConfigParser(strict=False, interpolation=None)
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            if "TerminalEmulator" not in entry.get("Categories", "").split(";") or entry.get("Hidden") == "true":
                continue
            tokens = _exec_tokens(entry.get("Exec", ""))
            binary = _binary(tokens)
            resolved = shutil.which(binary) if binary else None
            kind = os.path.basename(binary) if binary else ""
            if resolved and kind in SYNTAX and kind not in found:   # user's own entries come first
                found[kind] = Terminal(desktop_id, entry.get("Name", kind), tokens, kind)
    if shutil.which("xdg-terminal-exec") and "xdg-terminal-exec" not in found:
        found["xdg-terminal-exec"] = Terminal("xdg-terminal-exec", "Default terminal", ("xdg-terminal-exec",), "xdg-terminal-exec")
    return list(found.values())
