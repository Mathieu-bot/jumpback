"""Decide a resume (spec R4, R5, A8). Pure: returns what to launch, launches nothing."""
from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from typing import Iterable, Mapping

from .session import Session
from .terminal_syntax import Terminal, terminal_argv

# Everything variable is passed as $1..$4, never pasted into the script: no injection possible.
# Folder and variable are set by the script itself, not left to the terminal (some reuse a server process).
SCRIPT = """cd -- "$1" && {
  if [ -n "$2" ]; then export CLAUDE_CONFIG_DIR="$2"; else unset CLAUDE_CONFIG_DIR; fi
  "$3" --resume "$4"
}
exec "${SHELL:-/bin/sh}\""""

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


@dataclass(frozen=True, slots=True)
class Launch:
    argv: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Refusal:
    reason: str   # "bad_id", "already_open", "not_visible", "no_claude", "project_missing", "terminal_unavailable"


def config_var(config: str, default_config: str) -> str:
    """Value for CLAUDE_CONFIG_DIR: empty means "unset it" (setting it to ~/.claude changes the config file read)."""
    return "" if config == default_config else config


def choose_config(session: Session, seeing: Iterable[str], account_of: Mapping[str, str | None]) -> str | None:
    """A8: a config that sees the file, whose account spoke last; ties by path order."""
    seeing = sorted(seeing)
    matching = [c for c in seeing if session.last_account and account_of.get(c) == session.last_account]
    return (matching or seeing or [None])[0]


def plan(session: Session, config: str, seeing: Iterable[str], terminal: Terminal | None,
         offered: Iterable[Terminal], open_ids: frozenset[str], claude: str | None,
         project_exists: bool, default_config: str) -> Launch | Refusal:
    if not UUID.fullmatch(session.session_id):
        return Refusal("bad_id")
    if session.session_id in open_ids:
        return Refusal("already_open")
    if config not in set(seeing):
        return Refusal("not_visible")
    if not claude:
        return Refusal("no_claude")
    if not session.project or not project_exists:
        return Refusal("project_missing")
    if terminal is None or terminal not in set(offered):
        return Refusal("terminal_unavailable")
    command = ("/bin/sh", "-c", SCRIPT, "_", session.project, config_var(config, default_config), claude, session.session_id)
    return Launch(terminal_argv(terminal, command))


def resume_command(session: Session, config: str, default_config: str) -> str:
    """The command a person can paste in any terminal: always available, the fallback of every failure."""
    var = config_var(config, default_config)
    # ~/.claude means "no variable": an inherited one would resume under another account (R4).
    prefix = f"CLAUDE_CONFIG_DIR={shlex.quote(var)} " if var else "env -u CLAUDE_CONFIG_DIR "
    return f"cd {shlex.quote(session.project or '.')} && {prefix}claude --resume {shlex.quote(session.session_id)}"
