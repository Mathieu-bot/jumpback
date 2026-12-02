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
