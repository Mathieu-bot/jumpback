import json
import os

from jumpback.core.records import Record, Unreadable
from jumpback.core.tree import group_files
from jumpback.shell import files


def make_home(tmp_path):
    home = tmp_path / "home"
    shared = home / ".claude" / "projects" / "-p"
    shared.mkdir(parents=True)
    (shared / "s1.jsonl").write_text('{"type":"user"}\n{bad\n')
    (home / ".claude-b").mkdir()
    os.symlink(home / ".claude" / "projects", home / ".claude-b" / "projects")   # shared by link
    (home / ".claude-nothing").mkdir()                                            # no projects/: not a config
    sub = shared / "s1" / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-a1.jsonl").write_text("{}\n")
    (sub / "agent-a1.meta.json").write_text('{"toolUseId": "t1"}')
    (home / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "U1", "emailAddress": "a@x"}}))
    (home / ".claude" / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "WRONG"}}))
    (home / ".claude-b" / ".claude.json").write_text(json.dumps({"oauthAccount": {"accountUuid": "U2"}}))
    return home


def test_discover_and_find(tmp_path):
    home = make_home(tmp_path)
    other = tmp_path / "elsewhere"
    (other / "projects").mkdir(parents=True)
    configs = files.discover_configs(str(home), {"CLAUDE_CONFIG_DIR": str(other)}, extra=[str(tmp_path / "gone")])
    assert configs == (str(home / ".claude"), str(home / ".claude-b"), str(other))
    grouped = group_files(files.find_files(configs))
    assert len(grouped) == 1 and grouped[0].configs == (str(home / ".claude"), str(home / ".claude-b"))


def test_read_lines_and_vanished_file(tmp_path):
    home = make_home(tmp_path)
    lines = list(files.read_lines(str(home / ".claude/projects/-p/s1.jsonl")))
    assert isinstance(lines[0], Record) and isinstance(lines[1], Unreadable)
    assert list(files.read_lines(str(tmp_path / "missing.jsonl"))) == [Unreadable("file unreadable")]


def test_accounts_read_the_right_file(tmp_path):
    home = make_home(tmp_path)
    assert files.account_of(str(home / ".claude"), str(home)) == files.Account("U1", "a@x")   # ~/.claude.json
    assert files.account_of(str(home / ".claude-b"), str(home)) == files.Account("U2", ".claude-b")
    assert files.account_of(str(home / ".claude-nothing"), str(home)) is None


def test_subagents(tmp_path):
    home = make_home(tmp_path)
    (sa,) = files.subagents(str(home / ".claude/projects/-p/s1.jsonl"))
    assert sa.agent_id == "a1" and sa.meta == {"toolUseId": "t1"}


def test_claude_paths_cover_state_files_and_configs_without_projects(tmp_path):
    from jumpback.shell import files, store
    (tmp_path / ".claude.json").write_text("{}")
    (tmp_path / ".claude-new").mkdir()                         # no projects/ yet
    owned = files.claude_paths(str(tmp_path), {"CLAUDE_CONFIG_DIR": str(tmp_path / "elsewhere")}, ["~/extra"])
    for target in (".claude.json", ".claude-new/x.html", ".claude/x.html", "elsewhere/x.html"):
        assert not store.write_export(str(tmp_path / target), "x", owned), target
    assert (tmp_path / ".claude.json").read_text() == "{}"
    assert store.write_export(str(tmp_path / "out.html"), "ok", owned)
