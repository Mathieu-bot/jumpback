"""Disposable SQLite cache: session summaries and full-text search (spec C8, C9, A15).

Never a source of truth: delete it at any time, it is rebuilt from Claude Code's files.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from dataclasses import asdict
from typing import Callable, Iterable, Iterator

from ..core.records import Line
from ..core.session import PullRequest, Session, build_session
from ..core.thread import Message, Text, ToolCall, build_thread
from ..core.tree import SessionFile

SCHEMA_VERSION = 1
HIT_START, HIT_END = "\x02", "\x03"   # snippet markers, turned into nodes by the UI, never into HTML


def search_terms(query: str) -> str | None:
    """User text -> safe FTS5 query: every word quoted, prefix match, all required."""
    words = [w for w in query.split() if w.strip('"')]
    if not words:
        return None
    return " ".join('"' + w.replace('"', '""') + '"*' for w in words)


def index_rows(session: Session, lines: Iterable[Line]) -> Iterator[tuple[str, str]]:
    """A15: what was said, titles and one-line tool summaries; not tool output, not reasoning."""
    yield "", session.title
    for item in build_thread(lines):
        if isinstance(item, Message) and item.role != "meta":
            parts = [b.text for b in item.blocks if isinstance(b, Text)]
            parts += [f"{b.name} {b.summary}" for b in item.blocks if isinstance(b, ToolCall) and b.summary]
            if parts:
                yield item.uuid, "\n".join(parts)


def _session_from_json(raw: str) -> Session:
    d = json.loads(raw)
    d["accounts"] = tuple(d["accounts"])
    d["prs"] = tuple(PullRequest(**p) for p in d["prs"])
    return Session(**d)


class Index:
    def __init__(self, path: str):
        self._path = path
        self._lock = threading.Lock()
        self._db = self._open()

    def _open(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        try:
            db = self._connect()
        except sqlite3.DatabaseError:   # corrupted cache: rebuild, nothing is lost
            os.unlink(self._path)
            db = self._connect()
        return db

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._path, check_same_thread=False)
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            db.executescript("""
                DROP TABLE IF EXISTS files; DROP TABLE IF EXISTS fts;
                CREATE TABLE files(real TEXT PRIMARY KEY, mtime REAL, size INTEGER, configs TEXT, session TEXT);
                CREATE VIRTUAL TABLE fts USING fts5(key UNINDEXED, uuid UNINDEXED, text,
                                                    tokenize='unicode61 remove_diacritics 2');
            """)
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            db.commit()
        return db

    def refresh(self, files: Iterable[SessionFile], stat: Callable[[str], tuple[float, int] | None],
                read: Callable[[str], Iterable[Line]]) -> int:
        """C9: reindex files whose date or size changed; forget vanished ones. Returns files reparsed."""
        files = list(files)
        with self._lock:
            known = {r: (m, s, c) for r, m, s, c in self._db.execute("SELECT real, mtime, size, configs FROM files")}
        changed = 0
        for f in files:
            st = stat(f.real)
            if st is None:
                continue
            configs = json.dumps(f.configs)
            old = known.get(f.real)
            if old and (old[0], old[1]) == st:
                if old[2] != configs:
                    with self._lock:
                        self._db.execute("UPDATE files SET configs=? WHERE real=?", (configs, f.real))
                continue
            try:
                lines = list(read(f.real))
                session = build_session(f.real, lines, os.path.basename(f.real)[:-len(".jsonl")])
                rows = list(index_rows(session, lines)) if session else []
            except Exception:   # a file the parsers did not expect is skipped, never the whole history (C7)
                session, rows = None, []
            with self._lock:
                self._db.execute("DELETE FROM fts WHERE key IN (SELECT json_extract(session, '$.key') FROM files WHERE real=?)", (f.real,))
                self._db.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?,?)",
                                 (f.real, st[0], st[1], configs, json.dumps(asdict(session)) if session else None))
                if session:
                    self._db.executemany("INSERT INTO fts(key, uuid, text) VALUES (?,?,?)",
                                         [(session.key, uuid, text) for uuid, text in rows])
            changed += 1
        present = {f.real for f in files}
        with self._lock:
            for real in set(known) - present:
                self._db.execute("DELETE FROM fts WHERE key IN (SELECT json_extract(session, '$.key') FROM files WHERE real=?)", (real,))
                self._db.execute("DELETE FROM files WHERE real=?", (real,))
            self._db.commit()
        return changed

    def sessions(self) -> list[tuple[Session, tuple[str, ...]]]:
        """Every indexed session with the configurations that see its file."""
        with self._lock:
            rows = self._db.execute("SELECT session, configs FROM files WHERE session IS NOT NULL").fetchall()
        return [(_session_from_json(s), tuple(json.loads(c))) for s, c in rows]

    def search(self, query: str, limit: int = 500) -> list[tuple[str, str, str, int]]:
        """(session key, message uuid, snippet with markers, hits in session), best first, one per session."""
        terms = search_terms(query)
        if terms is None:
            return []
        with self._lock:
            rows = self._db.execute(
                f"SELECT key, uuid, snippet(fts, 2, '{HIT_START}', '{HIT_END}', '…', 16) FROM fts "
                "WHERE fts MATCH ? ORDER BY bm25(fts) LIMIT 5000", (terms,)).fetchall()
        best: dict[str, list] = {}
        for key, uuid, snippet in rows:
            if key not in best:
                best[key] = [key, uuid, snippet, 1]
                continue
            best[key][3] += 1
            if not best[key][1] and uuid:   # prefer a hit the reader can jump to over a title hit
                best[key][1:3] = [uuid, snippet]
        return [tuple(v) for v in list(best.values())[:limit]]
