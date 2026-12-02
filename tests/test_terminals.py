import os

from jumpback.shell.terminals import installed_terminals


def desktop(folder, name, body):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text("[Desktop Entry]\nType=Application\n" + body)


def test_installed_terminals(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for b in ("kitty", "tilix", "exo-open", "uxterm"):
        (bin_dir / b).write_text("#!/bin/sh\n")
        (bin_dir / b).chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    user, system = tmp_path / "user" / "applications", tmp_path / "sys" / "applications"
    desktop(user, "kitty.desktop", "Name=kitty\nCategories=System;TerminalEmulator;\nExec=env GLFW_IM_MODULE=ibus kitty %U\n")
    desktop(system, "kitty.desktop", "Name=Other kitty\nCategories=TerminalEmulator;\nExec=kitty\n")
    desktop(system, "tilix.desktop", "Name=Tilix\nCategories=GTK;TerminalEmulator;\nExec=tilix\n")
    desktop(system, "exo.desktop", "Name=Exo\nCategories=TerminalEmulator;\nExec=exo-open --launch TerminalEmulator\n")
    desktop(system, "ux.desktop", "Name=UXTerm\nCategories=TerminalEmulator;\nExec=uxterm\n")       # unknown syntax
    desktop(system, "gone.desktop", "Name=Gone\nCategories=TerminalEmulator;\nExec=foot\n")        # not installed
    desktop(system, "editor.desktop", "Name=Ed\nCategories=Utility;\nExec=tilix\n")
    desktop(system, "broken.desktop", "garbage [[[")
    env = {"XDG_DATA_HOME": str(tmp_path / "user"), "XDG_DATA_DIRS": str(tmp_path / "sys")}
    terms = installed_terminals(env, str(tmp_path))
    assert [(t.name, t.command, t.kind) for t in terms] == [
        ("kitty", ("env", "GLFW_IM_MODULE=ibus", "kitty"), "kitty"),   # user entry wins, env kept, %U dropped
        ("Tilix", ("tilix",), "tilix"),
    ]
