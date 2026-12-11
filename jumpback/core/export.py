"""One session -> a standalone HTML page or Markdown (spec A12, C10).

Default: the conversation only. technical=True adds reasoning, tool calls with their output and
images, the subagents they started, and abandoned branches. The HTML loads nothing from outside:
inline style, no script.
"""
from __future__ import annotations

import html
from typing import Iterable, Mapping, Sequence

from .markdown import to_nodes
from .nodes import Node
from .session import Session
from .thread import Compaction, Image, Item, Message, Notice, Text, Thinking, ToolCall

LABELS = {"user": "You", "assistant": "Claude", "meta": "Claude Code", "compaction": "Conversation summarised here",
          "thinking": "Reasoning", "tool": "Tool", "abandoned": "Abandoned branch", "agent": "Agent"}
Agents = Mapping[str, Sequence[Item]]   # subagent id -> its thread

CSS = """body{font:16px/1.6 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fff}
h1{font-size:1.4rem}.meta{color:#6e6e73;font-size:.85rem}.msg{margin:1.5rem 0}.who{font-weight:600;font-size:.85rem;color:#6e6e73}
.user{background:#f2f2f7;border-radius:12px;padding:.25rem 1rem}pre{background:#f5f5f7;padding:.75rem;overflow:auto;border-radius:8px}
code{font-family:ui-monospace,monospace;font-size:.9em}details{margin:.5rem 0}.sep{text-align:center;color:#6e6e73;margin:2rem 0}
img{max-width:100%}.agent{border-left:3px solid #8e8e93;padding-left:1rem}.abandoned{opacity:.6}table{border-collapse:collapse}td,th{border:1px solid #d2d2d7;padding:.25rem .5rem}
@media (prefers-color-scheme:dark){body{background:#1c1c1e;color:#f5f5f7}.user{background:#2c2c2e}pre{background:#2c2c2e}}"""


def _folder(project: str | None) -> str:
    """A12: the project's folder name only; its full path would reveal the user name and the folder tree."""
    return project.rstrip("/").rsplit("/", 1)[-1] if project else ""


def _visible(items: Iterable[Item], technical: bool) -> list[Item]:
    return [i for i in items if technical or not (isinstance(i, Message) and (i.abandoned or i.role == "meta" or i.aside))]


# ---------- Markdown ----------

def to_markdown(session: Session, items: Iterable[Item], technical: bool = False,
                labels: Mapping[str, str] = LABELS, agents: Agents = {}) -> str:
    out = [f"# {session.title}", "", f"_{_folder(session.project)} · {session.started or ''}_", ""]
    return "\n".join(out + _md_items(items, technical, labels, agents)).rstrip() + "\n"


def _md_items(items: Iterable[Item], technical: bool, labels: Mapping[str, str], agents: Agents) -> list[str]:
    out = []
    for item in _visible(items, technical):
        if isinstance(item, Compaction):
            out += ["---", f"*{labels['compaction']}*", "---", ""]
        elif isinstance(item, Notice) and technical:
            out += ["```", item.text, "```", ""]
        elif isinstance(item, Message):
            parts = _md_blocks(item, technical, labels, agents)
            if parts:
                tag = f" ({labels['abandoned']})" if item.abandoned else ""
                out += [f"**{labels.get(item.role, item.role)}**{tag}", ""] + parts
    return out


def _md_blocks(item: Message, technical: bool, labels: Mapping[str, str], agents: Agents) -> list[str]:
    out = []
    for b in item.blocks:
        if isinstance(b, Text):
            out += [b.text, ""]
        elif isinstance(b, Image):
            out += [f"![image](data:{b.media_type};base64,{b.data})", ""]
        elif isinstance(b, Thinking) and technical:
            out += [f"> *{labels['thinking']}*", ">", *(f"> {l}" for l in b.text.splitlines()), ""]
        elif isinstance(b, ToolCall) and technical:
            fence = "````"
            out += [f"*{labels['tool']} {b.name}* — `{b.summary}`", "", fence, b.input, fence, ""]
            if b.result:
                out += [fence, b.result, fence, ""]
            out += [f"![image](data:{i.media_type};base64,{i.data})\n" for i in b.images]
            if b.agent_id in agents:   # the subagent's own conversation, quoted where it was started
                out += [f"> *{labels['agent']}*", ">"]
                out += [f"> {l}" if l else ">" for l in _md_items(agents[b.agent_id], technical, labels, {})] + [""]
    return out


# ---------- HTML ----------

def to_html(session: Session, items: Iterable[Item], technical: bool = False, lang: str = "en",
            labels: Mapping[str, str] = LABELS, agents: Agents = {}) -> str:
    e = html.escape
    body = [f"<h1>{e(session.title)}</h1>",
            f"<p class=meta>{e(_folder(session.project))} · {e(session.started or '')}</p>",
            *_html_items(items, technical, labels, agents)]
    return (f"<!doctype html><html lang='{e(lang)}'><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<meta http-equiv=Content-Security-Policy content=\"default-src 'none'; style-src 'unsafe-inline'; img-src data:\">"
            f"<title>{e(session.title)}</title><style>{CSS}</style></head><body>{''.join(body)}</body></html>")


def _html_items(items: Iterable[Item], technical: bool, labels: Mapping[str, str], agents: Agents) -> list[str]:
    e = html.escape
    body = []
    for item in _visible(items, technical):
        if isinstance(item, Compaction):
            body.append(f"<p class=sep>— {e(labels['compaction'])} —</p>")
        elif isinstance(item, Notice) and technical:
            body.append(f"<pre>{e(item.text)}</pre>")
        elif isinstance(item, Message):
            inner = "".join(_html_block(b, technical, labels, agents) for b in item.blocks)
            if inner:
                cls = f"msg {e(item.role)}" + (" abandoned" if item.abandoned else "")
                body.append(f"<div class='{cls}'><p class=who>{e(labels.get(item.role, item.role))}</p>{inner}</div>")
    return body


def _html_block(b, technical: bool, labels: Mapping[str, str], agents: Agents) -> str:
    e = html.escape
    if isinstance(b, Text):
        return "".join(node_html(n) for n in to_nodes(b.text))
    if isinstance(b, Image):
        return f"<img alt='' src='data:{e(b.media_type)};base64,{e(b.data)}'>"
    if isinstance(b, Thinking) and technical:
        return f"<details><summary>{e(labels['thinking'])}</summary><pre>{e(b.text)}</pre></details>"
    if isinstance(b, ToolCall) and technical:
        result = f"<pre>{e(b.result)}</pre>" if b.result else ""
        images = "".join(_html_block(i, technical, labels, agents) for i in b.images)
        agent = (f"<div class=agent><p class=who>{e(labels['agent'])}</p>"
                 f"{''.join(_html_items(agents[b.agent_id], technical, labels, {}))}</div>") if b.agent_id in agents else ""
        return (f"<details><summary>{e(labels['tool'])} {e(b.name)} — <code>{e(b.summary)}</code></summary>"
                f"<pre>{e(b.input)}</pre>{result}{images}</details>{agent}")
    return ""


def node_html(node: Node) -> str:
    if isinstance(node, str):
        return html.escape(node)
    attrs = "".join(f" {k}=\"{html.escape(v)}\"" for k, v in node.attrs)
    if node.tag in ("br", "hr"):
        return f"<{node.tag}{attrs}>"
    return f"<{node.tag}{attrs}>{''.join(node_html(c) for c in node.children)}</{node.tag}>"
