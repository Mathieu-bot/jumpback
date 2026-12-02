"""Single instance without any socket (spec A19, R2): a pid file and SIGUSR1."""
from __future__ import annotations

import os
import signal
from typing import Callable

from .. import APP_ID


def pid_file(runtime_dir: str) -> str:
    return os.path.join(runtime_dir, f"{APP_ID}.pid")


def is_our_app(pid: int) -> bool:
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return APP_ID.encode() in f.read()
    except OSError:
        return False


def acquire(runtime_dir: str, is_ours: Callable[[int], bool] = is_our_app) -> bool:
    """True: we are the instance. False: another one runs and was asked to show its window."""
    path = pid_file(runtime_dir)
    try:
        with open(path) as f:
            other = int(f.read().strip())
    except (OSError, ValueError):
        other = 0
    if other and other != os.getpid() and is_ours(other):
        try:
            os.kill(other, signal.SIGUSR1)
            return False
        except OSError:
            pass  # it died in between: take over
    os.makedirs(runtime_dir, exist_ok=True)
    with open(path, "w") as f:
        f.write(str(os.getpid()))
    return True


def release(runtime_dir: str) -> None:
    path = pid_file(runtime_dir)
    try:
        with open(path) as f:
            mine = f.read().strip() == str(os.getpid())
        if mine:
            os.unlink(path)
    except OSError:
        pass
