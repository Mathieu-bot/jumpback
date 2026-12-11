import json

from jumpback.core.records import parse_line
from jumpback.core.state import RUNNING, session_state
from jumpback.core.thread import Compaction, Image, Message, Text, ToolCall, build_thread, tool_summary


def rec(**obj):
    return parse_line(json.dumps(obj).encode())


def user(uuid, parent, content, **kw):
    return rec(type="user", uuid=uuid, parentUuid=parent, message={"role": "user", "content": content}, **kw)


def asst(uuid, parent, content):
    return rec(type="assistant", uuid=uuid, parentUuid=parent, message={"role": "assistant", "content": content, "model": "m"})


def msgs(items):
    return [i for i in items if isinstance(i, Message)]


def test_edited_message_marks_old_branch_abandoned():
    items = build_thread([
        user("u1", None, "first try"), asst("a1", "u1", [{"type": "text", "text": "answer 1"}]),
        user("u2", None, "second try"), asst("a2", "u2", [{"type": "text", "text": "answer 2"}]),
    ])
    assert [(m.uuid, m.abandoned) for m in msgs(items)] == [("u1", True), ("a1", True), ("u2", False), ("a2", False)]


def test_parallel_tool_calls_are_not_abandoned_and_results_attach():
    items = build_thread([
        user("u1", None, "go"),
        asst("a1", "u1", [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls -la"}}]),
        asst("a2", "a1", [{"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "/x"}}]),
        user("r1", "a1", [{"type": "tool_result", "tool_use_id": "t1", "content": "files"}]),   # sibling branch
        user("r2", "a2", [{"type": "tool_result", "tool_use_id": "t2", "content": "text", "is_error": True}]),
        asst("a3", "r2", [{"type": "text", "text": "done"}]),
    ])
    m = msgs(items)
    assert not any(x.abandoned for x in m)
    assert [x.uuid for x in m] == ["u1", "a1", "a2", "a3"]   # result-only messages folded into their calls
    t1, t2 = m[1].blocks[0], m[2].blocks[0]
    assert (t1.summary, t1.result) == ("ls -la", "files")
    assert t2.is_error and t2.result == "text"


def test_compaction_is_crossed_and_shown():
    items = build_thread([
        user("u1", None, "before"),
        rec(type="system", subtype="compact_boundary", uuid="c", parentUuid=None, logicalParentUuid="u1"),
        user("u2", "c", "after"),
    ])
    assert isinstance(items[1], Compaction)
    assert not any(m.abandoned for m in msgs(items))


def test_images_whitelisted_and_agent_linked():
    png = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "AAA"}}
    svg = {"type": "image", "source": {"type": "base64", "media_type": "image/svg+xml", "data": "PHN2Zz4="}}
    items = build_thread([
        user("u1", None, [png, svg, {"type": "text", "text": "look"}]),
        asst("a1", "u1", [{"type": "tool_use", "id": "t1", "name": "Agent", "input": {"description": "explore"}}]),
        user("r1", "a1", [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}], toolUseResult={"agentId": "ag1"}),
        asst("a2", "r1", [{"type": "tool_use", "id": "t2", "name": "Agent", "input": {}}]),
    ], agent_by_tool={"t2": "ag2"})
    m = msgs(items)
    assert m[0].blocks == (Image("image/png", "AAA"), Text("look"))
    assert m[1].blocks[0].agent_id == "ag1" and m[2].blocks[0].agent_id == "ag2"


def test_orphan_result_stays_visible():
    m = msgs(build_thread([user("u1", None, [{"type": "tool_result", "tool_use_id": "zz", "content": "lost"}])]))
    assert isinstance(m[0].blocks[0], ToolCall) and m[0].blocks[0].result == "lost"


def test_send_message_summary():
    assert tool_summary("SendMessage", {"to": "reviewer", "message": "please  check"}) == "→ reviewer: please check"


def test_chain_runs_through_ignored_lines():
    items = build_thread([
        user("u1", None, "hi"),
        rec(type="attachment", uuid="x", parentUuid="u1"),
        asst("a1", "x", [{"type": "text", "text": "yo"}]),
    ])
    assert not any(m.abandoned for m in msgs(items))


def test_bookkeeping_is_set_aside_but_what_the_user_asked_is_not():
    def command(name, args=""):
        return f"<command-name>{name}</command-name>\n<command-message>{name[1:]}</command-message>\n<command-args>{args}</command-args>"

    items = msgs(build_thread([
        user("c", None, "<local-command-caveat>Run directly.</local-command-caveat>", isMeta=True),
        user("m", "c", command("/model")),
        user("o", "m", "<local-command-stdout>Set model</local-command-stdout>"),
        user("s", "o", "<command-message>ship</command-message>\n<command-name>/ship</command-name>"),
        user("x", "s", "Base directory for this skill", isMeta=True),
        user("p", "x", "pull all repos"),
        user("n", "p", "<task-notification>done</task-notification>"),
        user("h", "n", "<div> why does this not centre?"),
        user("b", "h", "<bash-input>ls</bash-input>"),
    ]))
    assert [(m.uuid, m.aside) for m in items] == [("c", True), ("m", True), ("o", True), ("s", False), ("x", True),
                                                  ("p", False), ("n", True), ("h", False), ("b", True)]
    text = {m.uuid: m.blocks[0].text for m in items}
    assert text["m"] == "/model" and text["s"] == "/ship" and text["o"] == "Set model" and text["b"] == "! ls"
    assert text["h"] == "<div> why does this not centre?"
    # output is not the user speaking; a typed command is, and a notification still counts as a turn (state.py)
    assert {m.uuid for m in items if m.role == "user"} == {"m", "s", "p", "n", "h", "b"}


def test_subagent_reports_are_set_aside_and_pasted_text_loses_its_wrapper():
    items = msgs(build_thread([
        user("u", None, 'look:\n<pasted_content id="b15b">\nfirst\nsecond\n</pasted_content id="b15b">\n\nclone it'),
        user("a", "u", "Another Claude session sent a message: <agent-message>done</agent-message>",
             isMeta=True, origin={"kind": "peer"}),
    ]))
    assert items[0].blocks[0].text == "look:\nfirst\nsecond\n\nclone it" and not items[0].aside
    assert items[1].aside


def test_task_notification_keeps_the_session_running():
    items = build_thread([
        user("u", None, "go"), asst("a", "u", [{"type": "text", "text": "started it"}]),
        user("n", "a", "<task-notification>done</task-notification>"),
    ])
    assert session_state(None, items) == RUNNING


def test_bash_output_shows_both_streams_without_tags():
    def shown(out, err):
        content = f"<bash-stdout>{out}</bash-stdout><bash-stderr>{err}</bash-stderr>"
        return msgs(build_thread([user("o", None, content)]))[0].blocks[0].text

    assert shown("built", "warning") == "built\nwarning"
    assert shown("", "not found") == "not found"
    assert shown("", "") == ""
