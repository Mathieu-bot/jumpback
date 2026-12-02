from hypothesis import given, settings, strategies as st

from jumpback.core.highlight import highlight
from jumpback.core.markdown import to_nodes
from jumpback.core.nodes import El, is_safe

INJECTIONS = [
    "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "[x](javascript:alert(1))",
    "[x](JaVaScRiPt:alert(1))", "[x]( data:text/html,<script>alert(1)</script>)", "![x](https://evil/t.png)",
    "<a href='javascript:x'>a</a>", "<svg onload=alert(1)>", "```html\n<script>x</script>\n```",
    "| a | b |\n|:-|-:|\n| <b onmouseover=x> | y |",
    "[x](/etc/passwd)", "[x](page.html)", "[x](ftp://h/f)", "<file:///etc/passwd>",  # markdown-it allows these
]


def flat(nodes):
    for n in nodes:
        if isinstance(n, El):
            yield n
            yield from flat(n.children)


@settings(max_examples=300)
@given(st.lists(st.sampled_from(list("<>[]()!`*_|-:#'\"= \nabcjsvript:/") + INJECTIONS), max_size=60).map("".join))
def test_fuzz_only_whitelisted_nodes(text):
    assert all(is_safe(n) for n in to_nodes(text))


def test_known_injections_stay_text():
    for text in INJECTIONS:
        nodes = to_nodes(text)
        assert all(is_safe(n) for n in nodes)
        assert not any(e.tag == "a" and not dict(e.attrs)["href"].startswith(("https://", "http://", "mailto:"))
                       for e in flat(nodes))


def test_structure():
    nodes = to_nodes("# T\n\n- **a** [l](https://x.y)\n- `c`\n\n```python\ndef f(): pass\n```")
    assert nodes[0] == El("h1", (), ("T",))
    ul = nodes[1]
    assert ul.tag == "ul" and ul.children[0].children[0] == El("strong", (), ("a",))   # tight list: no <p>
    assert El("a", (("href", "https://x.y"),), ("l",)) in flat(nodes)
    pre = nodes[2]
    assert pre.tag == "pre" and dict(pre.attrs) == {"data-lang": "python"}
    assert any(e.tag == "span" and e.attrs == (("class", "tok-k"),) for e in flat(nodes))


def test_highlight_keeps_text_and_falls_back():
    code = "def f(x):\n    return 'a'  # c"
    out = highlight(code, "python")
    assert "".join(n if isinstance(n, str) else n.children[0] for n in out) == code
    assert highlight("plain", "no-such-lang") == ("plain",)
    assert highlight("x", "", "a.unknownext") == ("x",)
