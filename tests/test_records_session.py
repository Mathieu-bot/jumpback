import json

from hypothesis import given, strategies as st

from jumpback.core.records import Ignored, Record, Unreadable, parse_line
from jumpback.core.session import build_session, session_key


def line(**obj):
    return parse_line(json.dumps(obj).encode())


@given(st.binary(max_size=300))
def test_parse_line_never_raises(raw):
    assert isinstance(parse_line(raw), (Record, Ignored, Unreadable))


def test_parse_line_classifies():
    assert isinstance(parse_line(b'{"type":"user"'), Unreadable)      # cut last line (edge case 2)
    assert isinstance(parse_line(b'[1,2]'), Unreadable)
    assert parse_line(b'{"type":"api-request"}') == Ignored("api-request")
    assert parse_line(b'{"type":"ai-title","aiTitle":"x"}').type == "ai-title"


def user(text, ts="2026-01-01T00:00:00Z", cwd="/p", **kw):
    return line(type="user", sessionId="S", cwd=cwd, timestamp=ts, message={"role": "user", "content": text}, **kw)


def test_only_technical_lines_is_not_a_session():
    assert build_session("/f", [line(type="ai-title", aiTitle="t"), parse_line(b"{")], "S") is None


def test_session_summary():
    lines = [
        line(type="session-owner", accountUuid="A"),
        user("<command-name>/clear</command-name>", ts="2026-01-01T00:00:00Z", cwd="/first"),
        user("Fix   the\nlogin bug", ts="2026-01-01T00:01:00Z", cwd="/second", gitBranch="main"),
        line(type="session-owner", accountUuid="B"),
        line(type="pr-link", prUrl="https://x/pr/1", prNumber=1, prRepository="o/r"),
        line(type="pr-link", prUrl="https://x/pr/1", prNumber=1, prRepository="o/r"),
        line(type="pr-link", prUrl="javascript:alert(1)", prNumber=2),           # R3: never a link
        line(type="session-owner", accountUuid="A"),
        line(type="api-request"), parse_line(b"{bad"),
    ]
    s = build_session("/real", lines, "S")
    assert s.project == "/first"                      # A7: first cwd
    assert s.title == "Fix the login bug"             # first real prompt, whitespace collapsed
    assert s.accounts == ("B", "A") and s.last_account == "A"
    assert [p.url for p in s.prs] == ["https://x/pr/1"] and s.branch == "main"
    assert (s.messages, s.ignored, s.unreadable) == (2, 1, 1)
    assert s.started == "2026-01-01T00:00:00Z" and s.ended == "2026-01-01T00:01:00Z"


def test_title_priority():
    base = [user("hello")]
    assert build_session("/f", base + [line(type="ai-title", aiTitle="AI")], "S").title == "AI"
    assert build_session("/f", base + [line(type="ai-title", aiTitle="AI"), line(type="agent-name", agentName="N")], "S").title == "N"
    assert build_session("/f", [line(type="user", sessionId="abcdef123456", message={"content": "<x>"})], "f").title == "abcdef12"


def test_session_key_differs_per_file():  # A11
    assert session_key("S", "/a") != session_key("S", "/b")
