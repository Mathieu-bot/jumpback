"""Found files -> one entry per real file (R6); sessions -> folder hierarchy (C2, C3)."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from .session import Session

UNKNOWN_PROJECT = ""


@dataclass(frozen=True, slots=True)
class FoundFile:
    config: str     # configuration directory the file was found under
    path: str       # path as found
    real: str       # canonical path (symlinks resolved)


@dataclass(frozen=True, slots=True)
class SessionFile:
    real: str
    configs: tuple[str, ...]  # every configuration that sees this file, sorted


@dataclass(frozen=True, slots=True)
class Folder:
    path: str                           # absolute folder path ("" = unknown project)
    label: str                          # what the tree shows, compressed chains joined with "/"
    sessions: tuple[str, ...]           # keys of sessions whose project is exactly this folder, newest first
    children: tuple["Folder", ...]
    last_activity: str                  # newest session end in the subtree ("" if none)
    accounts: tuple[tuple[str, int], ...]  # sessions per last account in the subtree, most first


def group_files(found: Iterable[FoundFile]) -> tuple[SessionFile, ...]:
    """R6: one entry per real file, whatever the number of configurations or links."""
    seen: dict[str, set[str]] = {}
    for f in found:
        seen.setdefault(f.real, set()).add(f.config)
    return tuple(SessionFile(real, tuple(sorted(cfgs))) for real, cfgs in sorted(seen.items()))


def build_tree(sessions: Iterable[Session], home: str = "") -> tuple[Folder, ...]:
    by_project: dict[str, list[Session]] = {}
    for s in sessions:
        by_project.setdefault(s.project or UNKNOWN_PROJECT, []).append(s)

    trie: dict = {}
    for project in by_project:
        node = trie
        parts = [p for p in project.split("/") if p] if project else [UNKNOWN_PROJECT]
        for part in parts:
            node = node.setdefault(part, {})

    def make(name: str, path: str, node: dict) -> Folder:
        own = sorted(by_project.get(path, ()), key=lambda s: s.ended or "", reverse=True)
        children = [make(child, f"{path}/{child}", sub) for child, sub in node.items()]
        if not own and len(children) == 1:  # compress a folder that only leads to one other
            only = children[0]
            return Folder(only.path, f"{name}/{only.label}", only.sessions, only.children, only.last_activity, only.accounts)
        children.sort(key=lambda f: f.last_activity, reverse=True)
        counts = Counter(s.last_account or "" for s in own)
        for c in children:
            counts.update(dict(c.accounts))
        last = max([own[0].ended or "" if own else ""] + [c.last_activity for c in children])
        return Folder(path, name, tuple(s.key for s in own), tuple(children), last,
                      tuple(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))))

    roots = []
    for name, node in trie.items():
        folder = make(name, "" if name == UNKNOWN_PROJECT else f"/{name}", node)
        roots.append(_home_label(folder, home))
    return tuple(sorted(roots, key=lambda f: f.last_activity, reverse=True))


def _home_label(folder: Folder, home: str) -> Folder:
    if folder.path == UNKNOWN_PROJECT:
        return folder
    label = "/" + folder.label
    if home and (folder.path == home or folder.path.startswith(home + "/")):
        label = "~" + folder.path[len(home):] if folder.path != home else "~"
    return Folder(folder.path, label, folder.sessions, folder.children, folder.last_activity, folder.accounts)
