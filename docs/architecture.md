# Architecture

**English** · [Français](architecture.fr.md)

One process, two layers: **a pure core** that computes and **a shell** that acts on the machine.
Rule and requirement IDs (R2, C10…) refer to the [spec](spec.md) (in French).

```
┌───────────────── window (pywebview + WebKitGTK) ────────────────┐
│  ui/  HTML · CSS · JS, no framework, system fonts               │
│   index.html  the page and its CSP    i18n.js  EN / FR strings  │
│   render.js   conversation → DOM, createElement/textContent (R3)│
│   app.js      list, tree, keyboard, dialogs, live updates       │
└───────────────▲──────────────────────────────┬──────────────────┘
                │ data (JSON)                  │ native bridge calls, no HTTP (R2)
┌───────────────┴──────────────────────────────▼──────────────────┐
│  shell/: the only place that touches the machine                │
│   bridge.py      the UI's API, identifiers only;                │
│                  rereads open sessions every 2 s (C16)          │
│   files.py       finds configurations, reads with "rb" (R1, C1) │
│   index.py       SQLite FTS5 cache in $XDG_CACHE_HOME (C8, C9)  │
│   processes.py   sessions/*.json registry + /proc (R5)          │
│   terminals.py   .desktop applications (C4)                     │
│   launcher.py    the only call to subprocess (R4)               │
│   focus.py       one strategy per environment (C5)              │
│   store.py       preferences ($XDG_CONFIG_HOME), favorites and  │
│                  notes ($XDG_DATA_HOME, A18), exports;          │
│                  every write is atomic                          │
│   instance.py    single instance: pid file + SIGUSR2 (A19)      │
└───────────────┬─────────────────────────────────────────────────┘
                │ frozen values
┌───────────────▼─────────────────────────────────────────────────┐
│  core/: the pure core (no disk, process or network access)      │
│   records.py   one JSONL line → a typed record (C7)             │
│   session.py   records → Session (project, accounts, title)     │
│   thread.py    main thread, branches, compactions (A16)         │
│   details.py   card: models, cost, files, continuation (C15)    │
│   state.py     "Working" / "Waiting for you" (A17)              │
│   highlight.py code → colored tokens (C14)                      │
│   tree.py      sessions → project tree (C2, C3, R6)             │
│   resume.py    → Launch(argv) or Refusal(reason) (R4, R5)       │
│   terminal_syntax.py  table of launch syntaxes (C4)             │
│   nodes.py     display nodes and their allowlist (R3)           │
│   markdown.py  Markdown → node tree, allowlist only (R3)        │
│   export.py    session → standalone HTML / Markdown (C10)       │
└─────────────────────────────────────────────────────────────────┘
```

## Structure rules

1. **`core/` imports nothing from `shell/`**, nor any module that touches the machine (`os`, `subprocess`, `socket`, `sqlite3`, `pathlib`, `io`, `webview`…), and never calls `open()`. A test reads the imports and fails otherwise ([tests/test_structure.py](../tests/test_structure.py)).
   Everything the core does can therefore be tested with in-memory data, without a real machine.
2. **Core values are frozen** (`@dataclass(frozen=True)`, tuples). The UI shows them; it never changes them.
3. **Errors are handled at the edges.** The core returns `Unreadable`, `Ignored` or `Refusal(reason)` instead of raising. The shell turns machine failures (a file gone, a missing terminal) into values of the same kind.
4. **One place per side effect**: one reader of Claude Code's files, one process launcher, one writer (cache and preferences).
5. **The bridge only accepts identifiers** (session, account, terminal) that must exist in the index. Never a path or a command coming from the UI.

## Data

| Data | Source of truth | Stored by Jumpback | If it is lost |
|---|---|---|---|
| Sessions | Claude Code's files (read-only) | — | — |
| Search index | derived from the sessions | `$XDG_CACHE_HOME/<app>/index.sqlite` | rebuilt at the next start |
| Preferences (last terminal, language, theme, notifications, added configurations) | the user | `$XDG_CONFIG_HOME/<app>/settings.json` | defaults |
| Favorites and notes | the user | `$XDG_DATA_HOME/<app>/userdata.json` | **lost**: the only data that cannot be rebuilt, hence the atomic write |

The index is never a source of truth: it can be deleted at any time.

## What can fail, and what still works

| Failure | What the user sees |
|---|---|
| New Claude Code format | sessions still show; unknown record types are skipped, and the details card says "N lines could not be read" |
| Corrupted index | it is rebuilt; nothing is lost |
| Terminal does not start | the resume command, ready to copy |
| Project folder deleted | resume refused, with the reason; rereading still works |
| Cannot switch to an already open session | "Already open in X, folder Y" |

## Decisions

The decision records are in French.

| # | Decision | Status |
|---|---|---|
| [001](decisions/001-application-desktop-sans-port.md) | Desktop app, no network port | accepted (prototype of 2026-12-03) |
| [002](decisions/002-coeur-pur-coque-fine.md) | Pure core, thin shell | accepted |
| [003](decisions/003-dependances.md) | Three dependencies, no more | accepted |
| [004](decisions/004-distribution-paquet-deb.md) | Ship a .deb package | accepted (version 0.1.1) |
