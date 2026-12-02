import json

from jumpback.shell.processes import ancestors, open_sessions, start_ticks


def fake_proc(tmp_path, pid, ppid, start, comm="claude"):
    d = tmp_path / "proc" / str(pid)
    d.mkdir(parents=True)
    rest = ["S", str(ppid)] + ["0"] * 17 + [start, "0"]
    (d / "stat").write_text(f"{pid} ({comm}) " + " ".join(rest))


def registry(tmp_path, name, **entry):
    d = tmp_path / "cfg" / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(entry.pop("raw", None) or json.dumps(entry))


def test_registry_checked_against_proc(tmp_path):
    fake_proc(tmp_path, 100, 50, "777", comm="weird ) name")
    fake_proc(tmp_path, 200, 1, "999")
    registry(tmp_path, "100.json", pid=100, sessionId="alive", procStart="777", status="busy", cwd="/p")
    registry(tmp_path, "200.json", pid=200, sessionId="reused", procStart="111")   # pid now belongs to another process
    registry(tmp_path, "300.json", pid=300, sessionId="dead", procStart="5")
    registry(tmp_path, "bad.json", raw="{not json")
    found = open_sessions([str(tmp_path / "cfg")], proc=str(tmp_path / "proc"))
    assert list(found) == ["alive"] and found["alive"].status == "busy"


def test_stat_parsing_and_ancestors(tmp_path):
    fake_proc(tmp_path, 300, 200, "1")
    fake_proc(tmp_path, 200, 100, "1")
    fake_proc(tmp_path, 100, 1, "1", comm="a (b) c")
    proc = str(tmp_path / "proc")
    assert start_ticks(100, proc) == "1"
    assert ancestors(300, proc) == [300, 200, 100]
