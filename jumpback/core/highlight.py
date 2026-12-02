"""Code -> coloured tokens as data (spec C14). A fixed set of classes, nothing else."""
from __future__ import annotations

from pygments.lexers import get_lexer_by_name, get_lexer_for_filename
from pygments.token import Comment, Keyword, Name, Number, Operator, String
from pygments.util import ClassNotFound

from .nodes import El, Node

MAX_CODE = 200_000  # beyond this, plain text: colouring would freeze the window
CLASSES = (("tok-c", Comment), ("tok-s", String), ("tok-n", Number), ("tok-k", Keyword),
           ("tok-f", Name.Function), ("tok-f", Name.Class), ("tok-b", Name.Builtin), ("tok-o", Operator))


def _class_of(ttype) -> str | None:
    return next((cls for cls, parent in CLASSES if ttype in parent), None)


def highlight(code: str, lang: str = "", filename: str = "") -> tuple[Node, ...]:
    lexer = None
    if len(code) <= MAX_CODE:
        try:
            lexer = get_lexer_by_name(lang) if lang else get_lexer_for_filename(filename) if filename else None
        except ClassNotFound:
            lexer = None
    if lexer is None:
        return (code,)
    out: list = []
    for ttype, value in lexer.get_tokens(code):
        cls = _class_of(ttype)
        if cls and value.strip():
            out.append(El("span", (("class", cls),), (value,)))
        elif out and isinstance(out[-1], str):
            out[-1] += value
        else:
            out.append(value)
    if code and not code.endswith("\n") and out and isinstance(out[-1], str) and out[-1].endswith("\n"):
        out[-1] = out[-1][:-1]  # pygments adds a final newline
    return tuple(out)
