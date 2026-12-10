"""Records -> the conversation as displayed (spec A16, C6, C13).

Everything is shown in file order. The main thread is the parent chain of the last
message, crossing compactions through logicalParentUuid. A message off that chain is
"abandoned" unless it shares a tool call with the chain (parallel tool calls).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Iterable, Mapping

from .records import Ignored, Line, Record

SUMMARY_MAX = 140
IMAGE_TYPES = frozenset({"image/png", "image/jpeg", "image/gif", "image/webp"})  # C14: never SVG
NOTICE_SUBTYPES = frozenset({"local_command", "informational"})
# What Claude Code writes in the user's name: tags around a command, its output or a notification.
PASTE_TAG = re.compile(r'</?pasted_content(?: id="[^"<>]*")?>\n?')   # the wrapper, never the pasted text
COMMAND = re.compile(r"\s*<command-(?:name|message)>")
BOOKKEEPING = re.compile(r"\s*<(local-command-stdout|local-command-stderr|local-command-caveat|bash-input|bash-stdout|bash-stderr|"
                         r"task-notification|system-reminder)>")


@dataclass(frozen=True, slots=True)
class Text:
    text: str


@dataclass(frozen=True, slots=True)
class Thinking:
    text: str


@dataclass(frozen=True, slots=True)
class Image:
    media_type: str
    data: str  # base64


@dataclass(frozen=True, slots=True)
class ToolCall:
    id: str
    name: str
    summary: str
    input: str                      # pretty JSON of the call input
    result: str | None
    is_error: bool
    images: tuple[Image, ...]       # images returned by the tool
    agent_id: str | None            # subagent started by this call (C6)


Block = Text | Thinking | Image | ToolCall


@dataclass(frozen=True, slots=True)
class Message:
    uuid: str
    role: str                       # "user", "assistant" or "meta" (injected by Claude Code)
    timestamp: str | None
    blocks: tuple[Block, ...]
    abandoned: bool
    model: str | None
    aside: bool = False             # Claude Code's bookkeeping, not something said; the reader may hide it


@dataclass(frozen=True, slots=True)
class Compaction:
    timestamp: str | None


@dataclass(frozen=True, slots=True)
class Notice:
    text: str
    timestamp: str | None


Item = Message | Compaction | Notice


def tool_summary(name: str, args: object) -> str:
    if not isinstance(args, dict):
        return ""
    if name == "SendMessage":
        text = f"→ {args.get('to', '?')}: {args.get('message') or args.get('content') or ''}"
    else:
        keys = ("command", "file_path", "notebook_path", "pattern", "url", "query", "description", "skill", "path", "prompt")
        text = next((str(args[k]) for k in keys if isinstance(args.get(k), str)), "")
        if not text:
            text = next((v for v in args.values() if isinstance(v, str)), "")
    line = " ".join(text.split())
    return line if len(line) <= SUMMARY_MAX else line[:SUMMARY_MAX - 1] + "…"


def _content_blocks(content: object) -> list[dict]:
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _image(block: dict) -> Image | None:
    src = block.get("source")
    if isinstance(src, dict) and src.get("type") == "base64" and src.get("media_type") in IMAGE_TYPES \
            and isinstance(src.get("data"), str):
        return Image(src["media_type"], src["data"])
    return None


def _result_parts(content: object) -> tuple[str, tuple[Image, ...]]:
    if isinstance(content, str):
        return content, ()
    texts, images = [], []
    for b in _content_blocks(content):
        if b.get("type") == "text" and isinstance(b.get("text"), str):
            texts.append(b["text"])
        elif b.get("type") == "image" and (img := _image(b)):
            images.append(img)
    return "\n".join(texts), tuple(images)


def _main_chain(lines: list[Line], records: list[Record]) -> set[str]:
    parent: dict[str, str | None] = {}
    for l in lines:
        if isinstance(l, Record) and isinstance(l.data.get("uuid"), str):
            parent[l.data["uuid"]] = l.data.get("parentUuid") or l.data.get("logicalParentUuid")
        elif isinstance(l, Ignored) and l.uuid:
            parent[l.uuid] = l.parent
    last = next((r.data.get("uuid") for r in reversed(records) if r.type in ("user", "assistant")), None)
    chain: set[str] = set()
    while isinstance(last, str) and last in parent and last not in chain:
        chain.add(last)
        last = parent[last]
    return chain


def _tool_ids(data: dict) -> set[str]:
    ids = set()
    for b in _content_blocks((data.get("message") or {}).get("content")):
        if b.get("type") == "tool_use" and isinstance(b.get("id"), str):
            ids.add(b["id"])
        elif b.get("type") == "tool_result" and isinstance(b.get("tool_use_id"), str):
            ids.add(b["tool_use_id"])
    return ids


def _tag(name: str, text: str) -> str:
    found = re.search(rf"<{name}>(.*?)</{name}>", text, re.S)
    return found.group(1).strip() if found else ""


def _local_commands(records: list[Record]) -> set[str]:
    """Commands Claude Code ran itself (/model, /effort): their output follows them. A skill command
    is followed by its instructions instead, and is something the user asked for."""
    parents = set()
    for r in records:
        content = (r.data.get("message") or {}).get("content")
        if r.type == "system" or (isinstance(content, str) and content.lstrip().startswith("<local-command-std")):
            parents.add(r.data.get("parentUuid"))
    return {p for p in parents if isinstance(p, str)}


def _injected(text: str, local: bool) -> tuple[str, bool]:
    """(what to display, set aside?) for a user-side text."""
    if COMMAND.match(text):
        return f"{_tag('command-name', text)} {_tag('command-args', text)}".strip(), local
    found = BOOKKEEPING.match(text)
    if not found:
        return text, False
    name = found.group(1)
    if name == "task-notification":
        return text, True
    if name in ("bash-stdout", "bash-stderr"):   # written together, either one may be empty
        return "\n".join(filter(None, (_tag("bash-stdout", text), _tag("bash-stderr", text)))), True
    inner = _tag(name, text)
    return (f"! {inner}" if name == "bash-input" else inner) or text, True


def build_thread(lines: Iterable[Line], agent_by_tool: Mapping[str, str] | None = None) -> tuple[Item, ...]:
    lines = list(lines)
    records = [l for l in lines if isinstance(l, Record)]
    chain = _main_chain(lines, records)
    chain_tools: set[str] = set()
    for r in records:
        if r.data.get("uuid") in chain:
            chain_tools |= _tool_ids(r.data)

    # First pass: tool results by call id, so calls can carry their result.
    results: dict[str, tuple[str, bool, tuple[Image, ...], str | None]] = {}
    for r in records:
        if r.type != "user":
            continue
        tur = r.data.get("toolUseResult")
        agent = tur.get("agentId") if isinstance(tur, dict) and isinstance(tur.get("agentId"), str) else None
        for b in _content_blocks((r.data.get("message") or {}).get("content")):
            if b.get("type") == "tool_result" and isinstance(b.get("tool_use_id"), str):
                text, images = _result_parts(b.get("content"))
                results[b["tool_use_id"]] = (text, bool(b.get("is_error")), images, agent)
    calls = {b.get("id") for r in records if r.type == "assistant"
             for b in _content_blocks((r.data.get("message") or {}).get("content")) if b.get("type") == "tool_use"}

    agents = agent_by_tool or {}
    local = _local_commands(records)
    items: list[Item] = []
    for r in records:
        d = r.data
        ts = d.get("timestamp") if isinstance(d.get("timestamp"), str) else None
        if r.type == "system":
            if d.get("subtype") == "compact_boundary":
                items.append(Compaction(ts))
            elif d.get("subtype") in NOTICE_SUBTYPES and isinstance(d.get("content"), str):
                items.append(Notice(d["content"], ts))
            continue
        if r.type not in ("user", "assistant"):
            continue
        msg = d.get("message") or {}
        blocks: list[Block] = []
        for b in _content_blocks(msg.get("content")):
            kind = b.get("type")
            if kind == "text" and isinstance(b.get("text"), str) and b["text"].strip():
                blocks.append(Text(PASTE_TAG.sub("", b["text"]) if r.type == "user" else b["text"]))
            elif kind == "thinking" and isinstance(b.get("thinking"), str) and b["thinking"].strip():
                blocks.append(Thinking(b["thinking"]))
            elif kind == "image" and (img := _image(b)):
                blocks.append(img)
            elif kind == "tool_use" and isinstance(b.get("id"), str):
                name = b.get("name") if isinstance(b.get("name"), str) else "?"
                text, err, images, agent = results.get(b["id"], (None, False, (), None))
                blocks.append(ToolCall(b["id"], name, tool_summary(name, b.get("input")),
                                       json.dumps(b.get("input"), indent=2, ensure_ascii=False),
                                       text, err, images, agent or agents.get(b["id"])))
            elif kind == "tool_result" and b.get("tool_use_id") not in calls:
                text, images = _result_parts(b.get("content"))  # orphan result: keep it visible
                blocks.append(ToolCall(str(b.get("tool_use_id")), "", "", "", text, bool(b.get("is_error")), images, None))
        if not blocks:
            continue
        uuid = d.get("uuid") if isinstance(d.get("uuid"), str) else ""
        abandoned = bool(chain) and uuid not in chain and not (_tool_ids(d) & chain_tools)
        role = "meta" if d.get("isMeta") else r.type
        aside = role == "meta"   # injected by Claude Code, subagent reports included
        if r.type == "user" and isinstance(blocks[0], Text):
            found = BOOKKEEPING.match(blocks[0].text)
            # output is not the user speaking; a notification stays a turn, Claude has yet to answer it (state.py)
            if found and found.group(1) not in ("bash-input", "task-notification"):
                role = "meta"
            shown, injected = _injected(blocks[0].text, uuid in local)
            blocks[0], aside = Text(shown), aside or injected
        model = msg.get("model") if isinstance(msg.get("model"), str) else None
        items.append(Message(uuid, role, ts, tuple(blocks), abandoned, model, aside))
    return tuple(items)
