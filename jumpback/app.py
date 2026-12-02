"""Start the window: single instance, local files only, no server (spec R2, R3, A19)."""
from __future__ import annotations

import os
import signal
import sys

from .shell import instance
from .shell.bridge import Bridge
from .shell.store import app_dirs

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "index.html")
UI_URL = "file://" + UI


def main() -> int:
    import webview
    from gi.repository import GLib

    env, home = os.environ, os.path.expanduser("~")
    runtime = app_dirs(env, home).runtime
    if not instance.acquire(runtime):
        return 0   # the running instance shows its window (A19)
    window = None
    bridge = Bridge(env, home, lambda: window)
    # An absolute file:// URL: pywebview starts its HTTP server only for relative paths (R2).
    window = webview.create_window("Jumpback", url=UI_URL, js_api=bridge, width=1280, height=820, min_size=(720, 480),
                                   text_select=True)

    def stay_home():
        # R3: the window only ever shows our own page; anything else is sent back.
        if (window.get_current_url() or "").split("#")[0] != UI_URL:
            window.load_url(UI_URL)

    def show_window():
        window.restore()
        window.show()
        return GLib.SOURCE_CONTINUE

    window.events.loaded += stay_home
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, show_window)
    try:
        webview.start(gui="gtk", private_mode=True, debug=bool(env.get("JUMPBACK_DEBUG")))
    finally:
        instance.release(runtime)
    return 0


if __name__ == "__main__":
    sys.exit(main())
