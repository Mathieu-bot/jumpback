"""The only shape rich text takes between the core and the UI (spec R3)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class El:
    tag: str
    attrs: tuple[tuple[str, str], ...]
    children: tuple["El | str", ...]


Node = El | str

# tag -> attributes it may carry. The core never hands the UI anything else.
ALLOWED: dict[str, frozenset[str]] = {
    **{t: frozenset() for t in ("p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "li", "blockquote", "code",
                                "em", "strong", "del", "hr", "br", "table", "thead", "tbody", "tr")},
    "ol": frozenset({"start"}),
    "th": frozenset({"align"}),
    "td": frozenset({"align"}),
    "pre": frozenset({"data-lang"}),
    "a": frozenset({"href"}),
    "span": frozenset({"class"}),
}
SAFE_SCHEMES = ("https://", "http://", "mailto:")


def safe_href(href: str) -> str | None:
    href = href.strip()
    return href if href.lower().startswith(SAFE_SCHEMES) else None


def is_safe(node: Node) -> bool:
    """Every element whitelisted, every attribute allowed, every href safe."""
    if isinstance(node, str):
        return True
    allowed = ALLOWED.get(node.tag)
    if allowed is None or any(k not in allowed for k, _ in node.attrs):
        return False
    if any(k == "href" and not safe_href(v) for k, v in node.attrs):
        return False
    return all(is_safe(c) for c in node.children)
