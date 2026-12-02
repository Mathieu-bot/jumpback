"""Markdown -> tree of whitelisted nodes (spec R3). Data, never HTML.

The UI builds the DOM from these nodes with createElement/textContent only.
"""
from __future__ import annotations

from markdown_it import MarkdownIt

from .highlight import highlight
from .nodes import El, Node, safe_href


_md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])

_TAGS = {"paragraph": "p", "bullet_list": "ul", "ordered_list": "ol", "list_item": "li", "blockquote": "blockquote",
         "table": "table", "thead": "thead", "tbody": "tbody", "tr": "tr", "th": "th", "td": "td",
         "em": "em", "strong": "strong", "s": "del"}


def to_nodes(text: str) -> tuple[Node, ...]:
    return _build(_md.parse(text))


def _build(tokens) -> tuple[Node, ...]:
    root: list[Node] = []
    stack: list[tuple[str, list[tuple[str, str]], list[Node]]] = []

    def out() -> list[Node]:
        return stack[-1][2] if stack else root

    for tok in tokens:
        kind = tok.type
        if kind.endswith("_open"):
            base = kind[:-5]
            tag = tok.tag if base == "heading" else _TAGS.get(base)
            if base == "link":
                href = safe_href(str(tok.attrGet("href") or ""))
                tag, attrs = ("a", [("href", href)]) if href else ("span", [])
            elif base == "paragraph" and tok.hidden:
                tag, attrs = "", []                        # tight list item: no <p>
            else:
                attrs = []
                if base == "ordered_list" and tok.attrGet("start"):
                    attrs.append(("start", str(int(tok.attrGet("start")))))
                style = str(tok.attrGet("style") or "")
                if base in ("th", "td") and style.startswith("text-align:"):
                    align = style.split(":", 1)[1].strip()
                    if align in ("left", "right", "center"):
                        attrs.append(("align", align))
            stack.append((tag or "", attrs, []))
        elif kind.endswith("_close"):
            if not stack:
                continue
            tag, attrs, children = stack.pop()
            if tag:
                out().append(El(tag, tuple(attrs), tuple(children)))
            else:
                out().extend(children)
        elif kind == "inline":
            out().extend(_build(tok.children or []))
        elif kind in ("fence", "code_block"):
            lang = (tok.info or "").strip().split(" ")[0][:30]
            attrs = (("data-lang", lang),) if lang else ()
            out().append(El("pre", attrs, (El("code", (), highlight(tok.content, lang)),)))
        elif kind == "code_inline":
            out().append(El("code", (), (tok.content,)))
        elif kind == "hr":
            out().append(El("hr", (), ()))
        elif kind == "hardbreak":
            out().append(El("br", (), ()))
        elif kind == "softbreak":
            out().append("\n")
        elif kind == "image":
            out().append(f"[{tok.content or 'image'}]")    # never load a remote image
        else:
            out().append(tok.content)                       # text, and anything unknown, as text
    return tuple(n for n in root if n != "")
