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
    uuid: str | None = None    # ignored lines can still sit in the parent chain (A16)
    parent: str | None = None


@dataclass(frozen=True, slots=True)
class Unreadable:
    reason: str


Line = Record | Ignored | Unreadable

# Fields the readers use as text or as dictionary keys; any other shape makes the line unreadable.
TEXT_FIELDS = ("uuid", "parentUuid", "logicalParentUuid", "sessionId", "subtype", "cwd", "timestamp", "gitBranch")


def parse_line(raw: bytes) -> Line:
    try:
        obj = json.loads(raw)
    except (ValueError, RecursionError):
        return Unreadable("invalid json")
    if not isinstance(obj, dict) or not isinstance(obj.get("type"), str):
        return Unreadable("no type")
    if obj["type"] not in USED_TYPES:
        uuid, parent = obj.get("uuid"), obj.get("parentUuid") or obj.get("logicalParentUuid")
        return Ignored(obj["type"], uuid if isinstance(uuid, str) else None, parent if isinstance(parent, str) else None)
    if any(obj.get(k) is not None and not isinstance(obj[k], str) for k in TEXT_FIELDS) \
            or obj.get("message") is not None and not isinstance(obj["message"], dict):
        return Unreadable("unexpected shape")
    return Record(obj["type"], obj)
