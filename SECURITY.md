# Security

**English** · [Français](SECURITY.fr.md)

## What the app promises

| Promise | Rule | How it is checked |
|---|---|---|
| No Claude Code file is ever modified, created or deleted | [R1](docs/spec.md#r1--lecture-seule) | fingerprints before and after the whole test suite; static check |
| No network port is ever opened | [R2](docs/spec.md#r2--aucun-port-réseau) | `ss` during a full run |
| Session content never runs in the window | [R3](docs/spec.md#r3--le-contenu-ne-sexécute-jamais) | fuzzing, an injection corpus, no dangerous HTML API in the UI |
| A resume only runs `claude --resume <id>`, with the id passed as an argument | [R4](docs/spec.md#r4--reprise-correcte) | property tests, a fake `claude` |
| Nothing leaves the machine without an explicit action (export, or copy to the clipboard) | [C10](docs/spec.md#7-comportements) | no external resource in the UI or in exports |

Every rule has a **buggy variant** in the tests. If the test does not catch it, the test is considered broken.

The linked rules are written in French.

## Why these promises

The app reads sessions that contain code, paths and sometimes secrets,
and it starts commands. Developer tools that serve their interface from a local server
have had serious vulnerabilities for exactly this reason: a web page open in the browser could send them requests
(DNS rebinding or cross-site requests) and run commands. That is why the app has no server ([decision 001](docs/decisions/001-application-desktop-sans-port.md)).

## Out of scope

- **Secrets inside sessions** stay readable by anyone using the user's desktop session. The app does not hide them; it does not send them anywhere either.
- **Exports and copies**: by default an export only contains the conversation, and its header names the project folder, not its full path. With "technical details", it contains the content of the files and commands Claude read. The user is warned before saving or copying.
- **An attacker who already has the user's rights** can read the sessions without going through the app.

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Do not open a public issue. Use **"Report a vulnerability"** in the repository's Security tab (GitHub private reporting).
You will get an answer within 7 days.
