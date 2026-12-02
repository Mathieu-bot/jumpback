import os
import shlex
import subprocess

from hypothesis import given, settings, strategies as st

from jumpback.core.resume import Launch, Refusal, choose_config, plan, resume_command
from jumpback.core.session import Session
from jumpback.core.terminal_syntax import SYNTAX, Terminal, terminal_argv

SID = "0325b892-84dc-4ec6-8234-063252d40cb8"
KITTY = Terminal("kitty.desktop", "kitty", ("/usr/bin/kitty",), "kitty")
TILIX = Terminal("com.gexperts.Tilix.desktop", "Tilix", ("/usr/bin/tilix",), "tilix")
DEFAULT = "/home/u/.claude"


def session(project="/p", sid=SID, accounts=("A",)):
    return Session("k", sid, "/f", project, "t", None, None, None, accounts, (), 1, 0, 0, None)


def ok(**kw):
    args = dict(session=session(), config="/home/u/.claude-b", seeing=["/home/u/.claude-b", DEFAULT], terminal=KITTY,
                offered=[KITTY, TILIX], open_ids=frozenset(), claude="/usr/bin/claude", project_exists=True,
                default_config=DEFAULT)
    args.update(kw)
    return plan(**args)


def test_refusals():
    assert ok(session=session(sid="x; rm -rf ~")) == Refusal("bad_id")
    assert ok(open_ids=frozenset({SID})) == Refusal("already_open")          # R5
    assert ok(config="/home/u/.claude-z") == Refusal("not_visible")
    assert ok(claude=None) == Refusal("no_claude")
    assert ok(project_exists=False) == Refusal("project_missing")
    assert ok(terminal=Terminal("x", "x", ("/x",), "kitty")) == Refusal("terminal_unavailable")


def run_inner(launch: Launch, tmp, env_extra):
    """Execute the command the terminal would run, with a fake claude that records what it receives."""
    out = tmp / "out.txt"
    inner = launch.argv[1:]  # kitty takes the command as is
    env = dict(os.environ, SHELL="/bin/true", OUT=str(out), **env_extra)
    subprocess.run(inner, env=env, cwd="/", check=True, timeout=10)
    return out.read_text()


def fake_claude(tmp):
    p = tmp / "fake claude"
    p.write_text('#!/bin/sh\nprintf "%s|%s|%s" "$(pwd)" "${CLAUDE_CONFIG_DIR-<unset>}" "$*" > "$OUT"\n')
    p.chmod(0o755)
    return str(p)


@settings(max_examples=25, deadline=None)
@given(name=st.text(alphabet=st.characters(blacklist_categories=("Cs", "Cc"), blacklist_characters="/\x00"), min_size=1, max_size=20)
       .filter(lambda n: n not in (".", "..")))
def test_r4_script_gets_folder_and_config(tmp_path_factory, name):
    tmp = tmp_path_factory.mktemp("r4")
    project = tmp / name
    project.mkdir()
    launch = ok(session=session(project=str(project)), claude=fake_claude(tmp))
    assert run_inner(launch, tmp, {"CLAUDE_CONFIG_DIR": "/leak"}) == f"{project}|/home/u/.claude-b|--resume {SID}"


def test_r4_default_config_unsets_the_variable(tmp_path):
    project = tmp_path / "p"
    project.mkdir()
    launch = ok(session=session(project=str(project)), config=DEFAULT, claude=fake_claude(tmp_path))
    assert run_inner(launch, tmp_path, {"CLAUDE_CONFIG_DIR": DEFAULT}).split("|")[1] == "<unset>"


def test_string_terminals_get_one_quoted_argument():
    cmd = ("/bin/sh", "-c", "echo \"$1\"; x='y'", "_", "a b'c")
    argv = terminal_argv(TILIX, cmd)
    assert argv[:2] == ("/usr/bin/tilix", "-e") and shlex.split(argv[2]) == list(cmd)
    assert all(not s.as_string or s.before for s in SYNTAX.values())


def test_choose_config_follows_last_speaker():
    seeing = ["/c/b", "/c/a", "/c/z"]
    accounts = {"/c/a": "X", "/c/b": "A", "/c/z": "A"}
    assert choose_config(session(accounts=("X", "A")), seeing, accounts) == "/c/b"   # A spoke last, ties by path
    assert choose_config(session(accounts=()), seeing, accounts) == "/c/a"


def test_copy_command_is_quoted():
    cmd = resume_command(session(project="/my proj"), "/home/u/.claude-b", DEFAULT)
    assert cmd == f"cd '/my proj' && CLAUDE_CONFIG_DIR=/home/u/.claude-b claude --resume {SID}"
    assert "&& env -u CLAUDE_CONFIG_DIR claude --resume" in resume_command(session(), DEFAULT, DEFAULT)
