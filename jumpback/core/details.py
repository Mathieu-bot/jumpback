"""Session card: models, versions, cost, files changed, continuation (spec C15)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .records import Line, Record

EDIT_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})


@dataclass(frozen=True, slots=True)
class Details:
    models: tuple[str, ...]
    versions: tuple[str, ...]
    cost_usd: float | None
    files: tuple[tuple[str, int], ...]   # (path, number of edits), first edited first
    continued_in: str | None             # sessionId that continues this one


def build_details(lines: Iterable[Line]) -> Details:
    models: dict[str, None] = {}
    versions: dict[str, None] = {}
    files: dict[str, int] = {}
    cost = continued = None
    for line in lines:
        if not isinstance(line, Record):
            continue
        d = line.data
        if line.type in ("user", "assistant") and isinstance(d.get("version"), str):
            versions[d["version"]] = None
        if line.type == "assistant":
            msg = d.get("message") or {}
            if isinstance(msg.get("model"), str) and not msg["model"].startswith("<"):
                models[msg["model"]] = None
            for b in msg.get("content") if isinstance(msg.get("content"), list) else ():
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in EDIT_TOOLS:
                    args = b.get("input") if isinstance(b.get("input"), dict) else {}
                    path = args.get("file_path") or args.get("notebook_path")
                    if isinstance(path, str):
                        files[path] = files.get(path, 0) + 1
        elif line.type == "cost-state" and isinstance(d.get("totalCostUSD"), (int, float)):
            cost = float(d["totalCostUSD"])
        elif line.type == "continued-in" and isinstance(d.get("continuedInSessionId"), str):
            continued = d["continuedInSessionId"]
    return Details(tuple(models), tuple(versions), cost, tuple(files.items()), continued)
