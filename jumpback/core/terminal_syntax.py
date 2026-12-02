"""How each known terminal takes a command to run (spec C4). One table, nowhere else."""
from __future__ import annotations

import shlex
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Syntax:
    before: tuple[str, ...]   # arguments between the terminal binary and the command
    as_string: bool           # the command must be one shell-quoted string
    tested: bool              # verified on a real machine (README compatibility matrix)


# Keyed by executable name, as found in the Exec= line of the terminal's .desktop file.
SYNTAX: dict[str, Syntax] = {
    "kitty": Syntax((), False, True),
    "tilix": Syntax(("-e",), True, True),
    "xterm": Syntax(("-e",), False, True),
    "gnome-terminal": Syntax(("--",), False, False),
    "konsole": Syntax(("-e",), False, False),
    "xfce4-terminal": Syntax(("-x",), False, False),
    "alacritty": Syntax(("-e",), False, False),
    "foot": Syntax((), False, False),
    "wezterm": Syntax(("start", "--"), False, False),
    "ghostty": Syntax(("-e",), False, False),
    "terminator": Syntax(("-x",), False, False),
    "mate-terminal": Syntax(("-x",), False, False),
    "xdg-terminal-exec": Syntax((), False, False),
}


@dataclass(frozen=True, slots=True)
class Terminal:
    id: str        # desktop file id, e.g. "kitty.desktop"; "xdg-terminal-exec" for the fallback
    name: str      # display name from the desktop file
    command: tuple[str, ...]   # the Exec= line without field codes, e.g. ("env", "GLFW_IM_MODULE=ibus", "/usr/bin/kitty")
    kind: str                  # key of SYNTAX


def terminal_argv(terminal: Terminal, command: tuple[str, ...]) -> tuple[str, ...]:
    syntax = SYNTAX[terminal.kind]
    tail = (shlex.join(command),) if syntax.as_string else command
    return (*terminal.command, *syntax.before, *tail)
