"""Which sessions are open right now (spec R5): the registry checked against /proc."""
from __future__ import annotations

import glob
import json
import os
from dataclasses import dataclass
from typing import Iterable

# shortcut: sessions opened by Claude Code versions without sessions/<pid>.json are not detected;
# upgrade by scanning /proc/*/cmdline for "--resume <id>" if such versions matter.


@dataclass(frozen=True, slots=True)
class OpenSession:
    session_id: str
    pid: int
    config: str
    cwd: str | None
    status: str | None      # "busy", ... written by Claude Code (A17)


def _stat_fields(pid: int, proc: str) -> list[str] | None:
    try:
        with open(f"{proc}/{pid}/stat", "rb") as f:
            raw = f.read().decode(errors="replace")
    except OSError:
        return None
    # the command name may contain spaces and parentheses: fields restart after the last ")"
    return raw[raw.rindex(")") + 2:].split() if ")" in raw else None


def start_ticks(pid: int, proc: str = "/proc") -> str | None:
    fields = _stat_fields(pid, proc)
    return fields[19] if fields and len(fields) > 19 else None   # field 22 of stat


def parent_pid(pid: int, proc: str = "/proc") -> int | None:
    fields = _stat_fields(pid, proc)
    return int(fields[1]) if fields and fields[1].isdigit() else None


def ancestors(pid: int, proc: str = "/proc") -> list[int]:
    chain, seen = [], set()
    while pid and pid > 1 and pid not in seen:
        seen.add(pid)
        chain.append(pid)
        pid = parent_pid(pid, proc) or 0
    return chain


def open_sessions(configs: Iterable[str], proc: str = "/proc") -> dict[str, OpenSession]:
    found: dict[str, OpenSession] = {}
    for config in configs:
        for path in glob.glob(os.path.join(config, "sessions", "*.json")):
            try:
                with open(path, "rb") as f:
                    entry = json.load(f)
            except (OSError, ValueError):
                continue
            if not isinstance(entry, dict):
                continue
            pid, sid, started = entry.get("pid"), entry.get("sessionId"), entry.get("procStart")
            if not isinstance(pid, int) or not isinstance(sid, str) or not isinstance(started, str):
                continue
            if start_ticks(pid, proc) != started:   # dead, or pid reused by another process
                continue
            status = entry.get("status") if isinstance(entry.get("status"), str) else None
            cwd = entry.get("cwd") if isinstance(entry.get("cwd"), str) else None
            found[sid] = OpenSession(sid, pid, config, cwd, status)
    return found
