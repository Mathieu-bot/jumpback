"""Start the window: single instance, local files only, no server (spec R2, R3, A19)."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import unquote

from . import APP_ID
from .shell import instance
from .shell.bridge import Bridge
from .shell.store import app_dirs, install_desktop_entry

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "index.html")
ICON = os.path.join(os.path.dirname(UI), "icon.svg")
UI_URL = Path(UI).as_uri()   # percent-encoded: install paths may hold spaces or accents


def install_desktop() -> int:
    """jumpback --install-desktop: add the app to the applications menu, once after installing."""
    data_home = os.path.dirname(app_dirs(os.environ, os.path.expanduser("~")).data)
    with open(ICON, encoding="utf-8") as f:
        icon = f.read()
    # The installed `jumpback` script, absolute, so it works from a virtual environment too. Not "python -m":
    # -m also imports modules from the folder the menu starts it in (a stray json.py would replace the real one).
    script = os.path.abspath(sys.argv[0])
    argv = [script] if os.path.basename(script) == "jumpback" else [sys.executable, "-m", "jumpback"]
    path = install_desktop_entry(data_home, argv, icon)
    print(f"Jumpback is now in your applications menu ({path}).")
    return 0


def main() -> int:
    if sys.argv[1:] == ["--install-desktop"]:
        return install_desktop()
    from gi.repository import GLib
    GLib.set_prgname(APP_ID)   # before GTK starts: the window class, so menus and taskbars match the entry
    GLib.set_application_name("Jumpback")
    import webview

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
        # Compared decoded, so an encoded or plain URI from WebKit both count as home (no reload loop).
        if unquote((window.get_current_url() or "").split("#")[0]) != unquote(UI_URL):
            window.load_url(UI_URL)

    def show_window():
        window.restore()
        window.show()
        return GLib.SOURCE_CONTINUE

    window.events.loaded += stay_home
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, instance.SIGNAL, show_window)
    try:
        webview.start(gui="gtk", private_mode=True, icon=ICON, debug=bool(env.get("JUMPBACK_DEBUG")))
    finally:
        instance.release(runtime)
    return 0


if __name__ == "__main__":
    sys.exit(main())
