"""Records of one file -> one Session summary (spec A4, A7, A11, C2)."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterable

from .nodes import safe_href
from .records import Ignored, Line, Record, Unreadable

TITLE_MAX = 90


@dataclass(frozen=True, slots=True)
class PullRequest:
    url: str
    number: int | None
    repository: str | None


@dataclass(frozen=True, slots=True)
class Session:
    key: str                     # unique even when two files share a sessionId (A11)
    session_id: str
    path: str                    # real path of the file
    project: str | None          # first cwd (A7)
    title: str
    started: str | None          # ISO timestamps
    ended: str | None
    branch: str | None           # last git branch seen
    accounts: tuple[str, ...]    # accountUuid, least to most recently active
    prs: tuple[PullRequest, ...]
    messages: int
    ignored: int
    unreadable: int
    version: str | None

    @property
    def last_account(self) -> str | None:
        """The account that spoke last (A8)."""
        return self.accounts[-1] if self.accounts else None


def session_key(session_id: str, real_path: str) -> str:
    return f"{session_id}:{hashlib.sha1(real_path.encode()).hexdigest()[:12]}"


def message_text(content: object) -> str:
    """Plain text of a message content (string or list of blocks), tools excluded."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b["text"] for b in content
                         if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
    return ""


def _first_prompt(data: dict) -> str | None:
    if data.get("isMeta") or data.get("isSidechain"):
        return None
    text = message_text((data.get("message") or {}).get("content")).strip()
    if not text or text.startswith("<"):  # slash commands and injected tags
        return None
    line = " ".join(text.split())
    return line if len(line) <= TITLE_MAX else line[:TITLE_MAX - 1] + "…"


def build_session(real_path: str, lines: Iterable[Line], file_stem: str) -> Session | None:
    """None when the file holds no conversation message (only technical lines)."""
    session_id = file_stem
    project = started = ended = branch = version = None
    accounts: list[str] = []
    prs: dict[str, PullRequest] = {}
    agent_name = ai_title = first_prompt = None
    messages = ignored = unreadable = 0
    for line in lines:
        if isinstance(line, Ignored):
            ignored += 1
            continue
        if isinstance(line, Unreadable):
            unreadable += 1
            continue
        d = line.data
        if line.type in ("user", "assistant"):
            messages += 1
            if isinstance(d.get("sessionId"), str):
                session_id = d["sessionId"]
            if project is None and isinstance(d.get("cwd"), str):
                project = d["cwd"]
            ts = d.get("timestamp")
            if isinstance(ts, str):
                started = started or ts
                ended = ts
            if isinstance(d.get("gitBranch"), str) and d["gitBranch"] not in ("", "HEAD"):
                branch = d["gitBranch"]
            if isinstance(d.get("version"), str):
                version = d["version"]
            if first_prompt is None and line.type == "user":
                first_prompt = _first_prompt(d)
        elif line.type == "session-owner" and isinstance(d.get("accountUuid"), str):
            if d["accountUuid"] in accounts:
                accounts.remove(d["accountUuid"])
            accounts.append(d["accountUuid"])
        elif line.type == "ai-title" and isinstance(d.get("aiTitle"), str):
            ai_title = d["aiTitle"]
        elif line.type == "agent-name" and isinstance(d.get("agentName"), str):
            agent_name = d["agentName"]
        elif line.type == "pr-link" and isinstance(d.get("prUrl"), str) and safe_href(d["prUrl"]):   # R3: web links only
            num = d.get("prNumber")
            prs[d["prUrl"]] = PullRequest(safe_href(d["prUrl"]), num if isinstance(num, int) else None,
                                          d.get("prRepository") if isinstance(d.get("prRepository"), str) else None)
    if messages == 0:
        return None
    title = agent_name or ai_title or first_prompt or session_id[:8]
    return Session(
        key=session_key(session_id, real_path), session_id=session_id, path=real_path, project=project,
        title=title, started=started, ended=ended, branch=branch, accounts=tuple(accounts),
        prs=tuple(prs.values()), messages=messages,
        ignored=ignored, unreadable=unreadable, version=version,
    )

