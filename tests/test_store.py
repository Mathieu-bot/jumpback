import os

import pytest

from jumpback.shell import store


def test_atomic_write_survives_a_crash(tmp_path, monkeypatch):
    path = str(tmp_path / "d" / "userdata.json")
    store.save_json(path, {"notes": {"s": "old"}})
    monkeypatch.setattr(os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        store.save_json(path, {"notes": {"s": "new"}})
    assert store.load_userdata(path)["notes"] == {"s": "old"}
    assert os.listdir(tmp_path / "d") == ["userdata.json"]          # no temp file left behind


def test_settings_are_validated(tmp_path):
    path = str(tmp_path / "settings.json")
    store.save_json(path, {"theme": "neon", "notifications": "yes", "terminal": "kitty.desktop", "evil": 1})
    s = store.load_settings(path)
    assert s["theme"] == "system" and s["notifications"] is False and s["terminal"] == "kitty.desktop" and "evil" not in s
    assert store.valid_setting("lang", "fr") and not store.valid_setting("lang", "xx")
    assert not store.valid_setting("extra_configs", [1]) and not store.valid_setting("unknown", 1)


def test_reading_details_are_shown_by_default_and_hidden_separately(tmp_path):
    path = str(tmp_path / "settings.json")
    s = store.load_settings(path)
    assert s["show_tools"] is True and s["show_thinking"] is True
    store.save_json(path, {"show_tools": False, "show_thinking": "no"})
    s = store.load_settings(path)
    assert s["show_tools"] is False and s["show_thinking"] is True
    assert store.valid_setting("show_thinking", False) and not store.valid_setting("show_tools", 0)


def test_finder_width_is_bounded(tmp_path):
    path = str(tmp_path / "settings.json")
    store.save_json(path, {"finder_width": 9000})
    assert store.load_settings(path)["finder_width"] is None
    assert store.valid_setting("finder_width", 320) and store.valid_setting("finder_width", None)
    assert not store.valid_setting("finder_width", 100) and not store.valid_setting("finder_width", True)


def test_export_refused_inside_a_config(tmp_path):  # R1
    cfg = tmp_path / ".claude"
    (cfg / "projects").mkdir(parents=True)
    assert not store.write_export(str(cfg / "projects" / "x.html"), "x", [str(cfg)])
    assert not (cfg / "projects" / "x.html").exists()
    assert store.write_export(str(tmp_path / "out.html"), "ok", [str(cfg)])


def test_menu_entry_starts_the_exact_command(tmp_path):
    import pytest
    gi = pytest.importorskip("gi")
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
    argv = [str(tmp_path / "my env $HOME" / "bin" / "python"), "-m", "jumpback"]     # spaces, $, accents survive
    argv[0] = argv[0].replace("env", "énv")
    os.makedirs(os.path.dirname(argv[0]))
    open(argv[0], "w").close()
    os.chmod(argv[0], 0o755)                                                     # Gio skips missing programs
    path = store.install_desktop_entry(str(tmp_path), argv, "<svg/>")
    info = Gio.DesktopAppInfo.new_from_filename(path)
    assert info.get_name() == "Jumpback" and info.get_icon().to_string() == "jumpback"
    assert GLib.shell_parse_argv(info.get_commandline())[1] == argv
    assert (tmp_path / "icons" / "hicolor" / "scalable" / "apps" / "jumpback.svg").read_text() == "<svg/>"


def test_menu_entry_escapes_twice_as_the_specification_asks(tmp_path):
    # Exec quoting (\" inside quotes), then string escaping of the value (every \ doubled).
    path = store.install_desktop_entry(str(tmp_path), ['/x "y"\\z/python', "-m", "jumpback"], "<svg/>")
    assert r'Exec="/x \\"y\\"\\\\z/python" -m jumpback' in open(path).read().splitlines()


def test_menu_entry_runs_the_installed_script_not_python_m(tmp_path, monkeypatch):
    # "python -m" would import modules from the folder the menu starts it in.
    from jumpback import app
    script = tmp_path / "venv" / "bin" / "jumpback"
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    monkeypatch.setattr(app.sys, "argv", [str(script), "--install-desktop"])
    app.install_desktop()
    entry = (tmp_path / "share" / "applications" / "jumpback.desktop").read_text()
    assert f"Exec={script}" in entry.splitlines()
