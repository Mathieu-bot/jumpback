"""Is an open session working or waiting for its user? (spec A17)"""
from __future__ import annotations

from typing import Iterable

from .thread import Item, Message, ToolCall

RUNNING, WAITING = "running", "waiting"


def session_state(registry_status: str | None, items: Iterable[Item]) -> str:
    if registry_status:  # written by Claude Code itself: trust it
        return RUNNING if registry_status == "busy" else WAITING
    last = next((i for i in reversed(tuple(items)) if isinstance(i, Message) and not i.abandoned and i.role != "meta"), None)
    if last is None or last.role != "assistant":
        return RUNNING
    # a tool call, answered or not, means Claude still has work to do with it
    return RUNNING if any(isinstance(b, ToolCall) for b in last.blocks) else WAITING
