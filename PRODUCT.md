# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Developers on Linux who work in Claude Code from a terminal, often with several Claude accounts (`CLAUDE_CONFIG_DIR`).
Two equal jobs, often by the same person:

- **Coming back**: find a past session in a few seconds and be back inside it, in the right account, folder and terminal.
- **Rereading**: understand what happened in a session (what was asked, what Claude did, which tools and subagents ran) without resuming anything.

## Product Purpose

A desktop switcher over the whole Claude Code history: search, read, and go back into a session. Success is a session found and resumed (or fully understood) in seconds, by keyboard, without ever touching the terminal history by hand.

## Positioning

Going back into the session is the product: the right account, the right folder, the terminal the user chose, and never a second copy of a session already open (the app goes to it instead). Reading is first-class too, but it is never the only verb.

## Operating Context

- Opened many times a day, often from a desktop shortcut, used for seconds, then closed or left behind.
- Runs beside the user's terminals; the hand stays on the keyboard (search, arrows, Enter).
- Sessions are long: hundreds to thousands of messages, tool calls, subagents, compactions.
- Any Linux desktop (GNOME, KDE, XFCE, tiling WMs), light or dark system themes.

## Capabilities and Constraints

- Read-only on Claude Code files; no network port, no server, no telemetry.
- Window is pywebview over WebKitGTK; UI is vanilla HTML/CSS/JS. The DOM is built with createElement/textContent only; CSP forbids inline scripts/styles and any external resource, so only system fonts and local files.
- English and French interface; light and dark themes following the system, with an override.
- Full keyboard use; the search field is focused at start.
- Exports: standalone HTML or Markdown file, or "Copy as Markdown" to the clipboard; conversation only by default, technical details on request with a warning; the header names the project folder, never its full path.

## Brand Commitments

- Name: Jumpback. Icon: the Enter key's ⏎ arrow in teal over a prompt cursor (`jumpback/ui/icon.svg`).
- Independent project, not affiliated with Anthropic.
- Must not look like any other session viewer; never name competitors in the product or its docs.

## Evidence on Hand

- The real app and its docs: `docs/spec.md`, `docs/mesures.md`, README.
- No testimonials, users, or benchmarks beyond `docs/mesures.md`; none may be invented.

## Product Principles

1. Coming back and rereading are equal: the switcher is fast, the reader is comfortable.
2. The keyboard is the main road; the mouse works everywhere too.
3. Calm, never busy: no dashboard, no wall of panels; detail appears when asked for.
4. Not a terminal costume: code looks like code, the rest of the interface does not.
5. Trust is shown, not claimed: read-only, the account used, and why something is refused are always visible where they matter.

## Accessibility & Inclusion

WCAG AA contrast in both themes, visible keyboard focus, ARIA tree/listbox semantics for the list, `prefers-reduced-motion` respected.
