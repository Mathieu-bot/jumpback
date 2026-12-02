"""The only module that starts processes (spec R4, C5, C16, C18)."""
from __future__ import annotations

import os
import shutil
import subprocess
from typing import Mapping, Sequence


def spawn(argv: Sequence[str]) -> bool:
    """Start a detached program (terminal, xdg-open, notify-send). True if it started."""
    try:
        subprocess.Popen(list(argv), cwd=os.path.expanduser("~"), start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def capture(argv: Sequence[str], timeout: float = 3) -> str | None:
    """Run a short query (wmctrl -lp, swaymsg -t get_tree...) and return its output, None on failure."""
    try:
        done = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def find_claude(env: Mapping[str, str], home: str) -> str | None:
    """Absolute path of claude: apps started from a menu often lack ~/.local/bin in their PATH."""
    extra = [os.path.join(home, p) for p in (".local/bin", ".claude/local", ".npm-global/bin", "bin")]
    path = os.pathsep.join([env.get("PATH", ""), *extra])
    return shutil.which("claude", path=path)


def notify(title: str, body: str) -> bool:
    if not shutil.which("notify-send"):
        return False
    # some notification servers read markup in the body: show session text as text
    safe = body.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return spawn(["notify-send", "--app-name=Jumpback", "--", title, safe])   # "--": a title may start with "-"


def open_with_system(target: str) -> bool:
    return bool(shutil.which("xdg-open")) and spawn(["xdg-open", target])
