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


def test_export_refused_inside_a_config(tmp_path):  # R1
    cfg = tmp_path / ".claude"
    (cfg / "projects").mkdir(parents=True)
    assert not store.write_export(str(cfg / "projects" / "x.html"), "x", [str(cfg)])
    assert not (cfg / "projects" / "x.html").exists()
    assert store.write_export(str(tmp_path / "out.html"), "ok", [str(cfg)])
