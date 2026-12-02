"""The only module that reads Claude Code's files, always in "rb" (spec R1, C1)."""
from __future__ import annotations

import glob
import json
import os
from dataclasses import dataclass
from typing import Iterable, Iterator, Mapping

from ..core.records import Line, Unreadable, parse_line
from ..core.tree import FoundFile


@dataclass(frozen=True, slots=True)
class Account:
    uuid: str
    label: str      # email address, else display name, else the config folder name


@dataclass(frozen=True, slots=True)
class SubagentFile:
    agent_id: str
    path: str
    meta: dict      # agent-<id>.meta.json, {} if missing or unreadable


def default_config(home: str) -> str:
    return os.path.join(home, ".claude")


def discover_configs(home: str, env: Mapping[str, str], extra: Iterable[str] = ()) -> tuple[str, ...]:
    """C1: ~/.claude, ~/.claude-*, $CLAUDE_CONFIG_DIR and manual additions that hold projects/."""
    candidates = [default_config(home), *sorted(glob.glob(os.path.join(home, ".claude-*"))), *extra]
    if env.get("CLAUDE_CONFIG_DIR"):
        candidates.append(env["CLAUDE_CONFIG_DIR"])
    seen, configs = set(), []
    for c in candidates:
        c = os.path.abspath(os.path.expanduser(c))
        if os.path.isdir(os.path.join(c, "projects")) and os.path.realpath(c) not in seen:
            seen.add(os.path.realpath(c))
            configs.append(c)
    return tuple(configs)


def claude_paths(home: str, env: Mapping[str, str], extra: Iterable[str] = ()) -> tuple[str, ...]:
    """Everything Claude Code owns, with or without projects/ (~/.claude.json included): never written to (R1)."""
    paths = [default_config(home), *glob.glob(os.path.join(home, ".claude*")), *extra]
    if env.get("CLAUDE_CONFIG_DIR"):
        paths.append(env["CLAUDE_CONFIG_DIR"])
    return tuple(os.path.abspath(os.path.expanduser(p)) for p in paths)


def find_files(configs: Iterable[str]) -> list[FoundFile]:
    found = []
    for config in configs:
        for path in glob.glob(os.path.join(config, "projects", "*", "*.jsonl")):
            try:
                found.append(FoundFile(config, path, os.path.realpath(path, strict=True)))
            except OSError:
                continue  # dangling link or vanished file
    return found


def read_lines(path: str) -> Iterator[Line]:
    try:
        with open(path, "rb") as f:
            for raw in f:
                yield parse_line(raw)
    except OSError:
        yield Unreadable("file unreadable")


def file_stat(path: str) -> tuple[float, int] | None:
    try:
        st = os.stat(path)
        return st.st_mtime, st.st_size
    except OSError:
        return None


def _read_json(path: str) -> dict:
    try:
        with open(path, "rb") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def account_of(config: str, home: str) -> Account | None:
    # Without CLAUDE_CONFIG_DIR, Claude Code reads ~/.claude.json, not ~/.claude/.claude.json.
    path = os.path.join(home, ".claude.json") if config == default_config(home) else os.path.join(config, ".claude.json")
    oauth = _read_json(path).get("oauthAccount")
    if not isinstance(oauth, dict) or not isinstance(oauth.get("accountUuid"), str):
        return None
    label = next((oauth[k] for k in ("emailAddress", "displayName") if isinstance(oauth.get(k), str) and oauth[k]),
                 os.path.basename(config))
    return Account(oauth["accountUuid"], label)


def subagents(session_path: str) -> list[SubagentFile]:
    folder = os.path.join(session_path[:-len(".jsonl")], "subagents")
    out = []
    for path in sorted(glob.glob(os.path.join(folder, "agent-*.jsonl"))):
        agent_id = os.path.basename(path)[len("agent-"):-len(".jsonl")]
        out.append(SubagentFile(agent_id, path, _read_json(path[:-len(".jsonl")] + ".meta.json")))
    return out


def is_dir(path: str | None) -> bool:
    return bool(path) and os.path.isdir(path)
