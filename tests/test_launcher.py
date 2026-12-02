import ast
from pathlib import Path

from jumpback.shell import launcher

ROOT = Path(__file__).resolve().parent.parent / "jumpback"


def test_only_launcher_starts_processes():
    users = set()
    for path in ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text())
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        if "subprocess" in names or calls & {"system", "popen", "execv", "execvp", "spawnv"}:
            users.add(path.name)
    assert users == {"launcher.py"}


def test_find_claude_beyond_menu_path(tmp_path):
    local = tmp_path / ".local" / "bin"
    local.mkdir(parents=True)
    (local / "claude").write_text("#!/bin/sh\n")
    (local / "claude").chmod(0o755)
    assert launcher.find_claude({"PATH": "/nonexistent"}, str(tmp_path)) == str(local / "claude")
    assert launcher.find_claude({"PATH": "/nonexistent"}, str(tmp_path / "nobody")) is None


def test_capture_and_spawn_failures_are_values():
    assert launcher.capture(["/nonexistent/binary"]) is None
    assert launcher.capture(["false"]) is None
    assert launcher.spawn(["/nonexistent/binary"]) is False


def test_notify_never_reads_the_title_as_an_option(monkeypatch):
    sent = []
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(launcher, "spawn", lambda argv: sent.append(argv) or True)
    launcher.notify("-u critical", "a <b> & c")
    assert sent == [["notify-send", "--app-name=Jumpback", "--", "-u critical", "a &lt;b&gt; &amp; c"]]
