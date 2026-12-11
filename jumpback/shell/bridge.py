"""The API the window calls (architecture rule 5): identifiers only, each checked against the index.

pywebview exposes every public method of Bridge; state lives in underscored attributes it does not expose.
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import asdict
from typing import Any, Callable, Mapping

from .. import APP_ID
from ..core import export as export_mod
from ..core.details import build_details
from ..core.markdown import to_nodes
from ..core.highlight import highlight
from ..core.nodes import Node, safe_href
from ..core.resume import Launch, choose_config, plan, resume_command
from ..core.session import Session
from ..core.state import WAITING, session_state
from ..core.thread import Compaction, Image, Message, Notice, Text, Thinking, ToolCall, build_thread
from ..core.tree import Folder, build_tree, group_files
from . import files, focus, launcher, processes, store, terminals
from .index import HIT_END, HIT_START, Index

RESULT_PREVIEW = 20_000      # characters of tool output sent when a call is opened; the rest on request
NOTE_MAX = 20_000
PREVIEW_CHARS = 60_000       # characters of the export preview sent to the window
LAUNCH_GRACE = 30            # seconds a just-launched session counts as open, until Claude Code registers it (R5)
REFRESH_EVERY = 10           # seconds between background rescans (C9)
NOTIFY_TITLE = {"": "Claude is waiting for you", "en": "Claude is waiting for you", "fr": "Claude attend ta réponse"}


def node_json(node: Node) -> Any:
    if isinstance(node, str):
        return node
    return [node.tag, dict(node.attrs), [node_json(c) for c in node.children]]


def snippet_parts(snippet: str) -> list[list]:
    """FTS snippet markers -> [[text, is_hit], ...]: the UI never parses HTML."""
    parts, hit, buf = [], False, ""
    for ch in snippet:
        if ch in (HIT_START, HIT_END):
            if buf:
                parts.append([buf, hit])
            buf, hit = "", ch == HIT_START
        else:
            buf += ch
    if buf:
        parts.append([buf, hit])
    return parts


class Bridge:
    def __init__(self, env: Mapping[str, str], home: str, window_getter: Callable[[], Any] = lambda: None):
        self._env, self._home = dict(env), home
        self._window = window_getter
        self._dirs = store.app_dirs(env, home)
        self._settings_path = os.path.join(self._dirs.config, "settings.json")
        self._userdata_path = os.path.join(self._dirs.data, "userdata.json")
        self._settings = store.load_settings(self._settings_path)
        self._userdata = store.load_userdata(self._userdata_path)
        self._index = Index(os.path.join(self._dirs.cache, "index.sqlite"))
        self._lock = threading.RLock()
        self._refresh_lock = threading.Lock()
        self._sessions: dict[str, tuple[Session, tuple[str, ...]]] = {}
        self._configs: tuple[str, ...] = ()
        self._accounts: dict[str, files.Account | None] = {}
        self._terminals = terminals.installed_terminals(env, home)
        self._claude = launcher.find_claude(env, home)
        self._open_state: dict[str, str] = {}
        self._launch_lock = threading.Lock()
        self._launched: dict[str, float] = {}    # session id -> when we started it
        self._poll_lock = threading.Lock()
        self._fallback: dict[str, tuple] = {}   # session id -> (file stamp, state) for registries without status
        self._last_refresh = 0.0
        self._generation = 0
        self._cached: tuple[str, str | None, tuple] | None = None   # (key, agent, items) of the last opened thread
        self._load_from_index()

    # ---------- loading ----------

    def _discover(self) -> None:
        self._configs = files.discover_configs(self._home, self._env, self._settings["extra_configs"])
        self._accounts = {c: files.account_of(c, self._home) for c in self._configs}

    def _load_from_index(self) -> None:
        self._discover()
        with self._lock:
            self._sessions = {s.key: (s, c) for s, c in self._index.sessions()}

    def refresh(self) -> dict:
        """Rescan Claude Code's folders and reindex what changed (C9). Safe to call often."""
        if not self._refresh_lock.acquire(blocking=False):
            return {"changed": 0, "generation": self._generation}
        try:
            self._discover()
            found = group_files(files.find_files(self._configs))
            changed = self._index.refresh(found, files.file_stat, files.read_lines)
            with self._lock:
                self._sessions = {s.key: (s, c) for s, c in self._index.sessions()}
                if changed:
                    self._generation += 1
                    self._cached = None
            self._last_refresh = time.monotonic()
            return {"changed": changed, "generation": self._generation}
        finally:
            self._refresh_lock.release()

    # ---------- what the window shows ----------

    def _account_list(self) -> list[dict]:
        seen: dict[str, str] = {}
        for acc in self._accounts.values():
            if acc:
                seen.setdefault(acc.uuid, acc.label)
        for s, _ in self._sessions.values():
            for uuid in s.accounts:
                seen.setdefault(uuid, uuid[:8])
        return [{"uuid": u, "label": l} for u, l in sorted(seen.items(), key=lambda kv: kv[1].lower())]

    def _summary(self, s: Session, configs: tuple[str, ...]) -> dict:
        return {"key": s.key, "id": s.session_id, "title": s.title, "project": s.project, "started": s.started,
                "ended": s.ended, "branch": s.branch, "account": s.last_account, "accounts": list(s.accounts),
                "prs": [asdict(p) for p in s.prs], "messages": s.messages, "configs": list(configs),
                "favorite": s.session_id in self._userdata["favorites"],
                "note": self._userdata["notes"].get(s.session_id, ""),
                "unreadable": s.unreadable, "version": s.version}

    def _folder_json(self, f: Folder) -> dict:
        return {"path": f.path, "label": f.label, "sessions": list(f.sessions),
                "children": [self._folder_json(c) for c in f.children], "last": f.last_activity,
                "accounts": [list(a) for a in f.accounts]}

    def overview(self) -> dict:
        with self._lock:
            sessions = list(self._sessions.values())
        accounts = self._account_list()
        return {
            "app": APP_ID,
            "accounts": accounts,
            "multi_account": len(accounts) > 1,
            "configs": [{"path": c, "label": (self._accounts.get(c).label if self._accounts.get(c) else os.path.basename(c)),
                         "account": self._accounts.get(c).uuid if self._accounts.get(c) else None} for c in self._configs],
            "sessions": [self._summary(s, c) for s, c in sessions],
            "tree": [self._folder_json(f) for f in build_tree([s for s, _ in sessions], self._home)],
            "terminals": [{"id": t.id, "name": t.name} for t in self._terminals],
            "claude": bool(self._claude),
            "settings": self._settings,
            "generation": self._generation,
            "home": self._home,
        }

    def search(self, query: str) -> list[dict]:
        if not isinstance(query, str) or len(query) > 500:
            return []
        return [{"key": k, "uuid": u, "snippet": snippet_parts(sn), "hits": h} for k, u, sn, h in self._index.search(query)]

    def _thread(self, key: str, agent_id: str | None = None) -> tuple:
        with self._lock:
            if self._cached and self._cached[:2] == (key, agent_id):
                return self._cached[2]
            generation = self._generation
        session, _ = self._sessions[key]
        agents = files.subagents(session.path)
        if agent_id is None:
            lines = list(files.read_lines(session.path))
            by_tool = {a.meta["toolUseId"]: a.agent_id for a in agents if isinstance(a.meta.get("toolUseId"), str)}
            items = build_thread(lines, by_tool)
            extra = (lines, agents)
        else:
            agent = next(a for a in agents if a.agent_id == agent_id)
            lines = list(files.read_lines(agent.path))
            items = build_thread(lines)
            extra = (lines, agents)
        result = (items, extra)
        with self._lock:
            if self._generation == generation:   # a refresh meanwhile may have changed the file: do not keep it
                self._cached = (key, agent_id, result)
        return result

    def _block_json(self, b, ref: str) -> dict:
        if isinstance(b, Text):
            return {"type": "text", "nodes": [node_json(n) for n in to_nodes(b.text)]}
        if isinstance(b, Thinking):
            return {"type": "thinking", "text": b.text}
        if isinstance(b, Image):
            return {"type": "image", "ref": ref}
        if isinstance(b, ToolCall):
            # Input and output are sent only when the call is opened (tool()): they are most of a session's weight.
            return {"type": "tool", "id": b.id, "name": b.name, "summary": b.summary, "has_result": b.result is not None,
                    "error": b.is_error, "images": [f"{ref}.{i}" for i in range(len(b.images))], "agent": b.agent_id}
        return {"type": "unknown"}

    def _items_json(self, items) -> list[dict]:
        out = []
        for n, item in enumerate(items):
            if isinstance(item, Message):
                out.append({"type": "message", "uuid": item.uuid, "role": item.role, "time": item.timestamp,
                            "abandoned": item.abandoned, "model": item.model, "aside": item.aside,
                            "blocks": [self._block_json(b, f"{n}.{i}") for i, b in enumerate(item.blocks)]})
            elif isinstance(item, Compaction):
                out.append({"type": "compaction", "time": item.timestamp})
            elif isinstance(item, Notice):
                out.append({"type": "notice", "text": item.text, "time": item.timestamp})
        return out

    def session(self, key: str, agent_id: str | None = None) -> dict | None:
        if key not in self._sessions or (agent_id is not None and not isinstance(agent_id, str)):
            return None
        try:
            items, (lines, agents) = self._thread(key, agent_id)
        except StopIteration:
            return None
        session, configs = self._sessions[key]
        attached = {i_b.agent_id for i in items if isinstance(i, Message) for i_b in i.blocks
                    if isinstance(i_b, ToolCall) and i_b.agent_id}
        payload = {"summary": self._summary(session, configs), "items": self._items_json(items),
                   "agents": [{"id": a.agent_id, "type": a.meta.get("agentType"), "description": a.meta.get("description"),
                               "attached": a.agent_id in attached} for a in agents]}
        if agent_id is None:
            d = build_details(lines)
            payload["details"] = {"models": list(d.models), "versions": list(d.versions), "cost": d.cost_usd,
                                  "files": [list(f) for f in d.files], "continued_in": self._key_of(d.continued_in)}
        return payload

    def _key_of(self, session_id: str | None) -> str | None:
        return next((k for k, (s, _) in self._sessions.items() if s.session_id == session_id), None) if session_id else None

    def _block(self, key: str, agent_id: str | None, ref: str):
        items, _ = self._thread(key, agent_id)
        n, i = (int(x) for x in ref.split(".")[:2])
        return items[n].blocks[i]

    def image(self, key: str, agent_id: str | None, ref: str) -> str | None:
        """data: URL of one image, loaded only when shown."""
        if key not in self._sessions or not isinstance(ref, str):
            return None
        try:
            parts = ref.split(".")
            block = self._block(key, agent_id, ".".join(parts[:2]))
            img = block if isinstance(block, Image) else block.images[int(parts[2])]
        except (ValueError, IndexError, AttributeError, StopIteration):
            return None
        return f"data:{img.media_type};base64,{img.data}"

    def tool(self, key: str, agent_id: str | None, ref: str) -> dict | None:
        """Body of one tool call, highlighted, with the output cut at RESULT_PREVIEW."""
        if key not in self._sessions or not isinstance(ref, str):
            return None
        try:
            b = self._block(key, agent_id, ref)
        except (ValueError, IndexError, StopIteration):
            return None
        if not isinstance(b, ToolCall):
            return None
        filename = b.summary if b.name in ("Read", "Write", "Edit") and '"file_path"' in b.input else ""
        result = b.result or ""
        return {"input": [node_json(n) for n in highlight(b.input, "json")],
                "result": [node_json(n) for n in highlight(result[:RESULT_PREVIEW], filename=filename)] if filename
                else result[:RESULT_PREVIEW],
                "truncated": len(result) > RESULT_PREVIEW}

    def full_result(self, key: str, agent_id: str | None, ref: str) -> str | None:
        if key not in self._sessions or not isinstance(ref, str):
            return None
        try:
            block = self._block(key, agent_id, ref)
        except (ValueError, IndexError, StopIteration):
            return None
        return block.result if isinstance(block, ToolCall) else None

    # ---------- open sessions (R5, A17, C16) ----------

    def poll(self) -> dict:
        """Called by the window every 2 s: open sessions, their state, background rescans."""
        # Calls run in their own threads: a slow poll is skipped, not overlapped (no double notification).
        if not self._poll_lock.acquire(blocking=False):
            return {"open": self._open_state, "generation": self._generation}
        try:
            return self._poll()
        finally:
            self._poll_lock.release()

    def _poll(self) -> dict:
        opened = processes.open_sessions(self._configs)
        states = {}
        for sid, o in opened.items():
            key = self._key_of(sid)
            if o.status or not key:
                states[sid] = session_state(o.status, ())
                continue
            # Fallback heuristic: parse apart (the reader's cache stays intact), again only when the file changed.
            path = self._sessions[key][0].path
            stamp = files.file_stat(path)
            if sid not in self._fallback or self._fallback[sid][0] != stamp:
                self._fallback[sid] = (stamp, session_state(None, build_thread(files.read_lines(path))))
            states[sid] = self._fallback[sid][1]
        if self._settings["notifications"]:
            for sid, state in states.items():
                if state == WAITING and self._open_state.get(sid) not in (None, WAITING):
                    key = self._key_of(sid)
                    title = self._sessions[key][0].title if key else sid[:8]
                    launcher.notify(NOTIFY_TITLE.get(self._settings["lang"] or "", NOTIFY_TITLE[""]), title)
        self._open_state = states
        if time.monotonic() - self._last_refresh > REFRESH_EVERY:
            threading.Thread(target=self.refresh, daemon=True).start()
        return {"open": states, "generation": self._generation}

    # ---------- resume (R4, R5, A1, A8, C5) ----------

    def resume_options(self, key: str) -> dict | None:
        if key not in self._sessions:
            return None
        session, configs = self._sessions[key]
        account_of = {c: (self._accounts.get(c).uuid if self._accounts.get(c) else None) for c in configs}
        default = choose_config(session, configs, account_of)
        last = self._settings["terminal"]
        ids = [t.id for t in self._terminals]
        return {"configs": [{"path": c, "label": self._accounts.get(c).label if self._accounts.get(c) else os.path.basename(c)}
                            for c in configs],
                "config": default,
                "terminals": [{"id": t.id, "name": t.name} for t in self._terminals],
                "terminal": last if last in ids else (ids[0] if ids else None),
                "command": resume_command(session, default, files.default_config(self._home)) if default else None}

    def copy_command(self, key: str, config: str) -> str | None:
        if key not in self._sessions or config not in self._sessions[key][1]:
            return None
        return resume_command(self._sessions[key][0], config, files.default_config(self._home))

    def resume(self, key: str, config: str, terminal_id: str) -> dict:
        # One resume at a time: pywebview runs each call in its own thread, and two quick Enter presses
        # would otherwise both see the session closed and start it twice (R5).
        with self._launch_lock:
            return self._resume(key, config, terminal_id)

    def _resume(self, key: str, config: str, terminal_id: str) -> dict:
        if key not in self._sessions:
            return {"ok": False, "reason": "unknown"}
        session, configs = self._sessions[key]
        opened = processes.open_sessions(self._configs)          # fresh, never cached (R5)
        if session.session_id in opened:
            o = opened[session.session_id]
            method = focus.focus(o.pid, self._env)
            if method:
                return {"ok": True, "action": "focused", "method": method}
            return {"ok": False, "reason": "open_elsewhere", "holder": focus.terminal_name(o.pid), "cwd": o.cwd}
        if time.monotonic() - self._launched.get(session.session_id, -LAUNCH_GRACE) < LAUNCH_GRACE:
            return {"ok": False, "reason": "already_open"}   # started a moment ago, not registered yet
        terminal = next((t for t in self._terminals if t.id == terminal_id), None)
        decision = plan(session, config, configs, terminal, self._terminals, frozenset(opened), self._claude,
                        files.is_dir(session.project), files.default_config(self._home))
        command = self.copy_command(key, config) if config in configs else None
        if not isinstance(decision, Launch):
            return {"ok": False, "reason": decision.reason, "command": command}
        if not launcher.spawn(decision.argv):
            return {"ok": False, "reason": "launch_failed", "command": command}
        self._launched[session.session_id] = time.monotonic()
        self._set("terminal", terminal_id)
        return {"ok": True, "action": "launched"}

    # ---------- small actions ----------

    def open_folder(self, key: str) -> bool:
        if key not in self._sessions:
            return False
        project = self._sessions[key][0].project
        return files.is_dir(project) and launcher.open_with_system(project)   # the path comes from the index (C18)

    def open_url(self, url: str) -> bool:
        href = safe_href(url) if isinstance(url, str) and len(url) <= 2000 else None
        return bool(href) and launcher.open_with_system(href)

    def set_favorite(self, key: str, on: bool) -> bool:
        if key not in self._sessions or not isinstance(on, bool):
            return False
        sid = self._sessions[key][0].session_id
        with self._lock:
            self._userdata["favorites"] = [f for f in self._userdata["favorites"] if f != sid] + ([sid] if on else [])
            store.save_json(self._userdata_path, self._userdata)
        return True

    def set_note(self, key: str, text: str) -> bool:
        if key not in self._sessions or not isinstance(text, str) or len(text) > NOTE_MAX:
            return False
        sid = self._sessions[key][0].session_id
        with self._lock:
            if text.strip():
                self._userdata["notes"][sid] = text
            else:
                self._userdata["notes"].pop(sid, None)
            store.save_json(self._userdata_path, self._userdata)
        return True

    def _set(self, name: str, value: Any) -> bool:
        if not store.valid_setting(name, value):
            return False
        with self._lock:
            self._settings[name] = value
            store.save_json(self._settings_path, self._settings)
        return True

    def set_setting(self, name: str, value: Any) -> bool:
        ok = self._set(name, value)
        if ok and name == "extra_configs":
            threading.Thread(target=self.refresh, daemon=True).start()
        return ok

    def _export_text(self, key: str, fmt: str, technical: bool, labels: dict | None, lang: str) -> str:
        session, _ = self._sessions[key]
        items, (_, agents) = self._thread(key)
        threads = {a.agent_id: build_thread(list(files.read_lines(a.path))) for a in agents} if technical else {}
        merged = dict(export_mod.LABELS)
        if isinstance(labels, dict):
            merged.update({k: v for k, v in labels.items() if k in merged and isinstance(v, str)})
        if fmt == "html":
            return export_mod.to_html(session, items, technical, lang if lang in ("en", "fr") else "en", merged, threads)
        return export_mod.to_markdown(session, items, technical, merged, threads)

    def export_preview(self, key: str, technical: bool, labels: dict | None = None) -> dict | None:
        """C10: what the export will contain, as Markdown text, before choosing where to save it."""
        if key not in self._sessions or not isinstance(technical, bool):
            return None
        text = self._export_text(key, "md", technical, labels, "en")
        return {"text": text[:PREVIEW_CHARS], "truncated": len(text) > PREVIEW_CHARS, "size": len(text.encode())}

    def export_markdown(self, key: str, technical: bool, labels: dict | None = None) -> str | None:
        """C10: the whole Markdown export, for "Copy as Markdown"."""
        if key not in self._sessions or not isinstance(technical, bool):
            return None
        return self._export_text(key, "md", technical, labels, "en")

    def export(self, key: str, fmt: str, technical: bool, labels: dict | None = None, lang: str = "en") -> dict:
        if key not in self._sessions or fmt not in ("html", "md") or not isinstance(technical, bool):
            return {"ok": False, "reason": "invalid"}
        window = self._window()
        if window is None:
            return {"ok": False, "reason": "no_window"}
        import webview  # only the export needs the dialog
        session, _ = self._sessions[key]
        safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in session.title)[:60].strip() or "session"
        chosen = window.create_file_dialog(webview.FileDialog.SAVE, directory=self._home,
                                           save_filename=f"{safe_title}.{fmt}")
        if not chosen:
            return {"ok": False, "reason": "cancelled"}
        path = chosen if isinstance(chosen, str) else chosen[0]
        text = self._export_text(key, fmt, technical, labels, lang)
        owned = files.claude_paths(self._home, self._env, self._settings["extra_configs"]) + self._configs
        if not store.write_export(path, text, owned):
            return {"ok": False, "reason": "inside_config"}
        return {"ok": True, "path": path}

