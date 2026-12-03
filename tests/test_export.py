import re

from jumpback.core.export import to_html, to_markdown
from jumpback.core.session import Session
from jumpback.core.thread import Compaction, Image, Message, Text, Thinking, ToolCall

S = Session("k", "sid", "/f", "/proj", "<script>alert(1)</script>", "2026-01-01", None, None, (), (), 1, 0, 0, None)
ITEMS = (
    Message("1", "user", None, (Text("Hello **world** [doc](https://x.y/d)"), Image("image/png", "QUJD")), False, None),
    Message("2", "assistant", None, (Thinking("secret plan"), ToolCall("t", "Read", "/etc/key", '{"file_path": "/etc/key"}',
                                                                        "API_KEY=abc", False, (), None),
                                     Text("Done.")), False, None),
    Compaction(None),
    Message("3", "user", None, (Text("old branch"),), True, None),
)


def test_default_export_is_the_conversation_only():  # A12
    for out in (to_html(S, ITEMS), to_markdown(S, ITEMS)):
        assert "Hello" in out and "Done." in out
        assert "secret plan" not in out and "API_KEY" not in out and "old branch" not in out


def test_technical_details_on_request():
    for out in (to_html(S, ITEMS, technical=True), to_markdown(S, ITEMS, technical=True)):
        assert "secret plan" in out and "API_KEY=abc" in out and "old branch" in out


def test_html_is_standalone_and_escaped():
    out = to_html(S, ITEMS, technical=True)
    assert "<script" not in out
    assert not re.search(r"""(src|href)\s*=\s*['"]?(?!data:)(https?:)?//""", out.replace("href=\"https://x.y/d\"", ""))
    assert "<strong>world</strong>" in out and "src='data:image/png;base64,QUJD'" in out


def test_technical_export_holds_subagents_and_tool_images():  # A12
    call = ToolCall("a", "Agent", "explore", "{}", "found it", False, (Image("image/png", "SU1H"),), "ag1")
    items = (Message("1", "assistant", None, (call,), False, None),)
    agents = {"ag1": (Message("x", "assistant", None, (Text("agent <b>says</b> hi"),), False, None),)}
    html_out, md_out = to_html(S, items, True, agents=agents), to_markdown(S, items, True, agents=agents)
    assert "agent &lt;b&gt;says&lt;/b&gt; hi" in html_out and "src='data:image/png;base64,SU1H'" in html_out
    assert "> agent <b>says</b> hi" in md_out and "data:image/png;base64,SU1H" in md_out
    for out in (to_html(S, items, agents=agents), to_markdown(S, items, agents=agents)):
        assert "says" not in out and "SU1H" not in out          # the default export stays the conversation only


def test_header_names_the_project_folder_not_its_full_path():  # A12
    s = Session("k", "sid", "/f", "/home/alice/clients/acme", "T", "2026-01-01", None, None, (), (), 1, 0, 0, None)
    for out in (to_html(s, ITEMS), to_markdown(s, ITEMS)):
        assert "acme" in out and "/home/alice" not in out and "alice" not in out
