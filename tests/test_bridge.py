import hashlib
import json
import os

import pytest

from jumpback.shell.bridge import Bridge, snippet_parts

SID = "0325b892-84dc-4ec6-8234-063252d40cb8"


def write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n")


@pytest.fixture
def home(tmp_path):
    home = tmp_path / "home"
    project = tmp_path / "work" / "api"
    project.mkdir(parents=True)
    write(home / ".claude" / "projects" / "-work-api" / f"{SID}.jsonl", [
        {"type": "session-owner", "accountUuid": "ACC-B"},
        {"type": "user", "uuid": "u1", "parentUuid": None, "sessionId": SID, "cwd": str(project),
         "timestamp": "2026-01-01T10:00:00Z", "message": {"content": "Réparer le **login**"}},
        {"type": "assistant", "uuid": "a1", "parentUuid": "u1", "sessionId": SID, "timestamp": "2026-01-01T10:01:00Z",
         "message": {"model": "m", "content": [{"type": "text", "text": "<img src=x onerror=alert(1)> done"},
                                              {"type": "tool_use", "id": "t1", "name": "Edit", "input": {"file_path": "/a.py"}}]}},
        {"type": "user", "uuid": "r1", "parentUuid": "a1", "sessionId": SID,
         "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}},
    ])
    (home / ".claude-b").mkdir()
    os.symlink(home / ".claude" / "projects", home / ".claude-b" / "projects")
    (home / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "ACC-A", "emailAddress": "a@x"}}))
    (home / ".claude-b" / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "ACC-B", "emailAddress": "b@x"}}))
    return home


def make(home):
    env = {"PATH": "/usr/bin:/bin", "XDG_CACHE_HOME": str(home / "c"), "XDG_CONFIG_HOME": str(home / "cf"),
           "XDG_DATA_HOME": str(home / "d"), "XDG_RUNTIME_DIR": str(home / "r"), "XDG_DATA_DIRS": str(home / "none")}
    bridge = Bridge(env, str(home))
    bridge.refresh()
    return bridge


def fingerprint(home):
    out = {}
    for top in home.glob(".claude*"):
        paths = [top] if top.is_file() else [p for p in top.rglob("*") if p.is_file()]
        for p in paths:
            out[str(p)] = (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
    return out


def test_whole_flow_is_read_only(home):  # R1
    before = fingerprint(home)
    assert len(before) == 3   # session file, ~/.claude.json, ~/.claude-b/.claude.json
    b = make(home)
    ov = b.overview()
    key = ov["sessions"][0]["key"]
    b.search("reparer")
    b.session(key)
    b.poll()
    b.resume_options(key)
    b.set_favorite(key, True)
    b.set_note(key, "à revoir")
    b.resume(key, str(home / ".claude-b"), "none")
    assert fingerprint(home) == before


def textOf(node):
    return node if isinstance(node, str) else "".join(textOf(c) for c in node[2])


def test_overview_and_session(home):
    b = make(home)
    ov = b.overview()
    assert ov["multi_account"] and len(ov["sessions"]) == 1          # one file seen through two configs (R6)
    s = ov["sessions"][0]
    assert s["title"] == "Réparer le **login**" and s["account"] == "ACC-B" and len(s["configs"]) == 2
    payload = b.session(s["key"])
    text = payload["items"][1]["blocks"][0]["nodes"]
    assert text[0][0] == "p" and "<img" in text[0][2][0]               # stays text, never markup
    assert payload["details"]["files"] == [["/a.py", 1]]
    tool = payload["items"][1]["blocks"][1]
    assert tool["name"] == "Edit" and "input" not in tool                # bodies stay out of the payload
    ref = "1.1"
    assert '"/a.py"' in "".join(textOf(n) for n in b.tool(s["key"], None, ref)["input"])
    assert b.tool(s["key"], None, "1.0") is None and b.tool("nope", None, ref) is None
    hit = b.search("login")[0]
    assert hit["key"] == s["key"] and ["login", True] in hit["snippet"]


def test_resume_uses_the_config_of_the_last_speaker_and_refuses_strangers(home):
    b = make(home)
    key = b.overview()["sessions"][0]["key"]
    opts = b.resume_options(key)
    assert opts["config"] == str(home / ".claude-b")                    # ACC-B spoke last (A8)
    assert b.resume("nope", opts["config"], "x") == {"ok": False, "reason": "unknown"}
    assert b.resume(key, "/etc", "x")["reason"] == "not_visible"       # a path from the UI is never trusted
    assert b.resume(key, opts["config"], "no-terminal")["reason"] in ("terminal_unavailable", "no_claude")
    assert b.copy_command(key, "/etc") is None


def test_open_url_only_web_links(home):
    b = make(home)
    assert not b.open_url("javascript:alert(1)") and not b.open_url("file:///etc/passwd") and not b.open_url(["x"])


def test_userdata_survives_restart(home):
    b = make(home)
    key = b.overview()["sessions"][0]["key"]
    assert b.set_note(key, "à revoir") and b.set_favorite(key, True) and not b.set_note("nope", "x")
    s = make(home).overview()["sessions"][0]
    assert s["note"] == "à revoir" and s["favorite"]


def test_snippet_parts():
    assert snippet_parts("a \x02hit\x03 b") == [["a ", False], ["hit", True], [" b", False]]


def test_two_quick_resumes_start_the_session_once(home, monkeypatch):  # R5
    import threading
    from jumpback.core.resume import Launch
    from jumpback.shell import bridge as bridge_mod
    b = make(home)
    key = b.overview()["sessions"][0]["key"]
    config = b.resume_options(key)["config"]
    spawned = []
    monkeypatch.setattr(bridge_mod.processes, "open_sessions", lambda configs: {})   # registry not written yet
    monkeypatch.setattr(bridge_mod, "plan", lambda *a: Launch(("true",)))
    monkeypatch.setattr(bridge_mod.launcher, "spawn", lambda argv: spawned.append(argv) or True)
    results = []
    threads = [threading.Thread(target=lambda: results.append(b.resume(key, config, "t"))) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(spawned) == 1
    assert sorted(r.get("reason", "") for r in results) == ["", "already_open", "already_open", "already_open", "already_open"]


def test_poll_fallback_parses_again_only_when_the_file_changes(home, monkeypatch):  # C16
    from jumpback.shell import bridge as bridge_mod
    from jumpback.shell.processes import OpenSession
    b = make(home)
    monkeypatch.setattr(bridge_mod.processes, "open_sessions",
                        lambda configs: {SID: OpenSession(SID, 1, str(home / ".claude"), "/w", None)})   # no status
    parsed = []
    real = bridge_mod.build_thread
    monkeypatch.setattr(bridge_mod, "build_thread", lambda lines, *a: parsed.append(1) or real(lines, *a))
    b.poll(); b.poll()
    assert len(parsed) == 1 and SID in b.poll()["open"]
    path = next((home / ".claude" / "projects").rglob("*.jsonl"))
    with open(path, "a") as f:
        f.write("\n")
    b.poll()
    assert len(parsed) == 2


def test_export_preview_shows_what_the_file_will_hold(home):  # C10, A12
    b = make(home)
    key = b.overview()["sessions"][0]["key"]
    plain, technical = b.export_preview(key, False), b.export_preview(key, True)
    assert "done" in plain["text"] and '"file_path"' not in plain["text"] and not plain["truncated"]
    assert '"file_path"' in technical["text"] and technical["size"] > plain["size"]
    assert b.export_preview("nope", False) is None and b.export_preview(key, "yes") is None


def test_copy_as_markdown_is_the_markdown_export(home):  # C10
    b = make(home)
    key = b.overview()["sessions"][0]["key"]
    assert b.export_markdown(key, False) == b._export_text(key, "md", False, None, "en")
    assert '"file_path"' in b.export_markdown(key, True)
    assert b.export_markdown("nope", False) is None and b.export_markdown(key, "yes") is None
