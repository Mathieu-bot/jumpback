import json

from jumpback.core.details import build_details
from jumpback.core.records import parse_line
from jumpback.core.state import RUNNING, WAITING, session_state
from jumpback.core.thread import Message, Text, ToolCall


def rec(**o):
    return parse_line(json.dumps(o).encode())


def test_details():
    d = build_details([
        rec(type="user", version="2.1.1", message={"content": "x"}),
        rec(type="assistant", version="2.1.2", message={"model": "claude-opus-5-5", "content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "/a.py"}},
            {"type": "tool_use", "name": "Write", "input": {"file_path": "/b.py"}},
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "/a.py"}},
            {"type": "tool_use", "name": "Bash", "input": {"command": "rm x"}}]}),
        rec(type="assistant", message={"model": "<synthetic>", "content": []}),
        rec(type="cost-state", totalCostUSD=1.5), rec(type="cost-state", totalCostUSD=2.25),
        rec(type="continued-in", continuedInSessionId="next"),
    ])
    assert d.models == ("claude-opus-5-5",) and d.versions == ("2.1.1", "2.1.2")
    assert d.files == (("/a.py", 2), ("/b.py", 1)) and d.cost_usd == 2.25 and d.continued_in == "next"


def msg(role, *blocks, abandoned=False):
    return Message("u", role, None, blocks, abandoned, None)


def call(result):
    return ToolCall("t", "Bash", "", "", result, False, (), None)


def test_state():
    assert session_state("busy", []) == RUNNING
    assert session_state("idle", [msg("user", Text("x"))]) == WAITING          # registry wins
    assert session_state(None, [msg("user", Text("q")), msg("assistant", Text("a"))]) == WAITING
    assert session_state(None, [msg("assistant", call(None))]) == RUNNING      # tool still running
    assert session_state(None, [msg("assistant", call("ok"))]) == RUNNING       # result being processed
    assert session_state(None, [msg("assistant", Text("a")), msg("user", Text("x"), abandoned=True)]) == WAITING
    assert session_state(None, [msg("user", Text("q"))]) == RUNNING
