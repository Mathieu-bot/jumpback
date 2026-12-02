"""Single instance without any socket (spec A19, R2): a pid file and SIGUSR2."""
from __future__ import annotations

import os
import signal
import stat
from typing import Callable

from .. import APP_ID

SIGNAL = signal.SIGUSR2   # not SIGUSR1: WebKit's JavaScript engine uses it for its garbage collector


def pid_file(runtime_dir: str) -> str:
    return os.path.join(runtime_dir, f"{APP_ID}.pid")


def is_our_app(pid: int) -> bool:
    """Python running our script or module; a shell whose command line merely mentions the name is not us."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            args = f.read().split(b"\0")
    except OSError:
        return False
    if len(args) < 2 or not os.path.basename(args[0]).startswith(b"python"):
        return False
    me = APP_ID.encode()
    return os.path.basename(args[1]) == me or args[1:3] == [b"-m", me]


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
            os.kill(other, SIGNAL)
            return False
        except OSError:
            pass  # it died in between: take over
    # The folder may be the /tmp fallback: it must be ours and private, and the file is never followed
    # through a link, or another user could make us overwrite one of our files. If not, run without the pid file.
    try:
        os.makedirs(runtime_dir, mode=0o700, exist_ok=True)
        st = os.lstat(runtime_dir)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            return True
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    except OSError:
        return True
    with os.fdopen(fd, "w") as f:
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
