"""One JSONL line -> one typed value (spec C7). Never raises."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

# Record types the app reads; every other type is counted as ignored (docs/claude-code-format.md).
USED_TYPES = frozenset({
    "user", "assistant", "system", "session-owner", "ai-title", "agent-name",
    "pr-link", "cost-state", "continued-in",
})


@dataclass(frozen=True, slots=True)
class Record:
    type: str
    data: dict[str, Any]  # the parsed object; read-only by convention


@dataclass(frozen=True, slots=True)
class Ignored:
    type: str


@dataclass(frozen=True, slots=True)
class Unreadable:
    reason: str


Line = Record | Ignored | Unreadable


def parse_line(raw: bytes) -> Line:
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return Unreadable("invalid json")
    if not isinstance(obj, dict) or not isinstance(obj.get("type"), str):
        return Unreadable("no type")
    if obj["type"] not in USED_TYPES:
        return Ignored(obj["type"])
    return Record(obj["type"], obj)
