<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.png">
    <img src="docs/images/logo-light.png" alt="Jumpback" width="411">
  </picture>
</h1>

**English** · [Français](README.fr.md)

[![tests](https://github.com/Mathieu-bot/jumpback/actions/workflows/tests.yml/badge.svg)](https://github.com/Mathieu-bot/jumpback/actions/workflows/tests.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-0b7a6f)](LICENSE) ![platform: Linux](https://img.shields.io/badge/platform-Linux-0b7a6f)

**Search your Claude Code history. Jump back into any session in an instant.**

[**Download for Debian / Ubuntu**](https://github.com/Mathieu-bot/jumpback/releases/latest/download/jumpback.deb) · [Website](https://mathieu-bot.github.io/jumpback/)

Type a few words, read the conversation, press `Enter`: you are back in the session,
in your terminal, with the right account. On Linux, read-only, with no server.

> Status: **preview**. Tested on Debian 12 with XFCE (X11); other desktops are waiting for your feedback.
> Comments are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

![Jumpback: typing “token” finds the session, the conversation opens on the right, a subagent's work unfolds on its own lane, then commands and reasoning are switched off](docs/images/demo.gif)

## Why

Hunting for an old session in the terminal puts you off looking for it at all. This app:

1. **Finds**: full-text search across your whole history, grouped by project, with title, date, branch and PR.
2. **Lets you reread**: the conversation shown in a readable form, with **subagents and their exchanges** right where they were called. Rereading never launches anything.
3. **Takes you back into the session**: with the right account, in the right folder, in the terminal of your choice. If the session is already open, the app goes to it instead of starting a second one.
4. **Touches nothing**: no Claude Code file is ever modified, no port is opened.

![A subagent forks off the main thread onto its own lane and merges back; an abandoned branch shows as a dotted lane](docs/images/subagents.png)

Only want what was said? In Settings, switch off commands, tool calls and Claude Code's own messages, and Claude's reasoning, each on its own. Subagents stay in place.

Several accounts (`CLAUDE_CONFIG_DIR`)? They all live in the same tree. Only one account? You will never hear about it.

### Why not just `/resume`?

`/resume` is great when you remember which session you want. Jumpback is for when you don't: it searches inside the conversations themselves, across all your projects and accounts, and lets you reread a session, subagents included, before deciding to resume it.

*Independent project, neither affiliated with nor endorsed by Anthropic.*

## Install

On **Debian 12, Ubuntu 22.04 or newer, Linux Mint and Pop!_OS**: download [jumpback.deb](https://github.com/Mathieu-bot/jumpback/releases/latest/download/jumpback.deb), then

```sh
sudo apt install ~/Downloads/jumpback.deb
```

apt brings GTK and WebKit if they are missing, and Jumpback appears in your applications menu.
To remove it: `sudo apt remove jumpback`.

### From source (other distributions)

You need Python 3.10 or newer and WebKitGTK 4.1. On Debian or Ubuntu:

```sh
sudo apt install python3-venv python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1
sudo apt install wmctrl          # optional: go to a session that is already open, on X11
```

Then get the code and install it:

```sh
git clone https://github.com/Mathieu-bot/jumpback.git && cd jumpback
python3 -m venv --system-site-packages .venv   # --system-site-packages: to see the system's GTK and WebKit
.venv/bin/pip install .
.venv/bin/jumpback --install-desktop           # once: adds Jumpback to the applications menu
```

From then on, Jumpback starts from the applications menu, like any other application.
To bring back a window that is already open, start it again: it comes to the front instead of opening twice.
A desktop keyboard shortcut to Jumpback therefore works as a global shortcut.

No service runs in the background: the app does nothing while its window is closed.

## Keyboard

| Key | Action |
|---|---|
| type | search the whole history |
| `↑` `↓` | pick a session: it shows on the right |
| `Enter` | jump back into the session (or go to it if it is already open) |
| `Ctrl+K` | back to the search |
| `Ctrl+F` | find in the session shown |
| `Ctrl+Home` `Ctrl+End` | start or real end of the session |
| `Alt+↑` `Alt+↓` | your previous or next message in the session |
| `Esc` | clear the search |

With a mouse or touchpad, the strip on the reader's right edge is a map of the whole session: hover one of your messages to see how it starts, click to jump to it. The buttons in the corner do the same as the shortcuts.

## Share a session

**Export…** in the session's header saves it as a single file you can send to anyone:

- a **web page** that opens in any browser and loads nothing from the internet, or **Markdown**, to paste into an issue or a document;
- by default, **the conversation only**: your messages and Claude's answers;
- with **Include technical details**, it also holds Claude's reasoning, the tool calls and their output, the subagents and the abandoned branches. These contain the content of the files and commands Claude read, so check before sharing;
- a preview shows what the file will contain before you choose where to save it;
- **Copy as Markdown** puts the same Markdown in the clipboard, to paste straight into an issue or a chat.

The file starts with the session's title, the name of its project folder (never the full path, which would reveal your user name) and its date. Nothing is uploaded anywhere: you decide who gets it.

## What is guaranteed

| Promise | Checked by |
|---|---|
| Read-only: no Claude Code file is ever modified | fingerprints before and after the whole test suite |
| No network port, no telemetry, no CDN | `ss` during the tests, resource checks |
| Session content cannot run anything in the window | fuzzing and static checks |
| Resuming runs exactly the right command, with the right account | property tests |

The details, and what each test must catch: [SECURITY.md](SECURITY.md) and [docs/spec.md](docs/spec.md) (the spec is in French).

## Compatibility

| Desktop | X11 | Wayland | Go to an open session |
|---|---|---|---|
| GNOME | ❓ | ❓ | ❓ |
| KDE Plasma | ❓ | ❓ | ❓ |
| XFCE | ✅ | — | ✅ (`wmctrl`) |
| Hyprland (CachyOS) | — | ✅ | ❓ |
| sway | — | ❓ | ❓ |

| Terminal | Resume | Go to the exact tab |
|---|---|---|
| kitty | ✅ (Debian 12, CachyOS) | ❓ (`allow_remote_control`) |
| GNOME Terminal / Ptyxis | ❓ | — |
| Konsole | ❓ | — |
| Tilix | ✅ | — |
| WezTerm | ❓ | ❓ |
| Alacritty / foot | ❓ | — |
| XTerm | ✅ | — |

✅ tested · ❌ does not work · ❓ not tested yet. Tested on your machine? [Tell us in one minute](https://github.com/Mathieu-bot/jumpback/issues/new?template=compatibility.yml), or send a PR.

## Documentation

The architecture and the Claude Code format notes are in English and French; the spec, the decisions and the measurements are in French.

| To… | Read |
|---|---|
| understand what the app does and why | [docs/spec.md](docs/spec.md) |
| understand the code | [docs/architecture.md](docs/architecture.md), [docs/decisions/](docs/decisions/) |
| see the measurements (memory, speed) | [docs/mesures.md](docs/mesures.md) |
| repair after a Claude Code update | [docs/claude-code-format.md](docs/claude-code-format.md) |
| report a vulnerability | [SECURITY.md](SECURITY.md) |
| contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |
