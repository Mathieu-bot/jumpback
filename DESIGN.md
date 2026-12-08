---
name: Jumpback
description: A desktop switcher over Claude Code history, drawn as a commit graph.
colors:
  lane-teal: "#0b7a6f"
  lane-teal-dark: "#3cc9b8"
  finder-ground: "#e6efed"
  reader-surface: "#fbfcfc"
  raised: "#d5e3e0"
  ink: "#15201f"
  muted: "#4b5a58"
  line: "#c6d6d2"
  hit: "#c4ebe5"
  user-tint: "#ecf2f1"
  lane-off: "#8d9a98"
  danger: "#b42318"
  lane-amber: "#a85d00"
  lane-magenta: "#b0237a"
  lane-blue: "#2f62d9"
  lane-green: "#2a7d3a"
  dark-ground: "#0f1918"
  dark-surface: "#161b1d"
  dark-raised: "#22302e"
  dark-ink: "#e6eceb"
  dark-muted: "#9fb0ad"
  dark-line: "#2b3937"
typography:
  title:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.015em"
  search:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.45
  reading:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  body:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.45
  code:
    fontFamily: "ui-monospace, JetBrains Mono, DejaVu Sans Mono, monospace"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.45
rounded:
  base: "4px"
  ref: "2px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "16px"
  lg: "32px"
  gutter: "64px"
components:
  button:
    backgroundColor: "{colors.raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "6px 12px"
  button-hover:
    backgroundColor: "{colors.line}"
  button-primary:
    backgroundColor: "{colors.lane-teal}"
    textColor: "#ffffff"
    rounded: "{rounded.base}"
    padding: "7px 16px"
  search-field:
    backgroundColor: "{colors.reader-surface}"
    textColor: "{colors.ink}"
    typography: "{typography.search}"
    rounded: "{rounded.base}"
    padding: "10px 12px"
  ref-label:
    textColor: "{colors.ink}"
    rounded: "{rounded.ref}"
    padding: "0 6px"
  user-body:
    backgroundColor: "{colors.user-tint}"
    rounded: "{rounded.base}"
    padding: "10px 14px"
---

# Design System: Jumpback

## Overview

**Creative North Star: "The Commit Graph"**

A Claude Code session is drawn the way `git log --graph` draws history. The main conversation is one teal lane. Each subagent forks off onto its own coloured lane and merges back. Abandoned branches run as dotted grey side lanes. A compaction is a ring node across the lane. The shape of a session reads before a single line of it does.

The shell sits on the main lane's colour: the finder pane is tinted teal-grey, the reader is a cool near-white, the dark variant is a teal-black finder beside a graphite reader. Controls are flat, one 4px radius, with square git-style ref labels. Rank comes from weight and size, not from decoration. It is a tool opened many times a day for seconds, so it is dense, quiet and keyboard-first.

**Key Characteristics:**
- One teal lane carries identity, action, selection and focus.
- Four fixed agent lane colours (amber, magenta, blue, green), stable per subagent id.
- Flat: depth from tonal layers and hairlines, almost no shadow.
- System sans for everything; mono only for code, branch names, paths and tool arguments.
- Light and dark follow the system, with a manual override.

## Colors

A teal main lane over cool neutrals, with four warm-to-cool lane colours reserved for subagents.

### Primary
- **Main Lane Teal** (#0b7a6f light, #3cc9b8 dark): the main conversation rail, session nodes, the primary button, links, focus ring, selection, search highlight on the current match, branch ref label, live state.

### Secondary
- **Agent Lanes** (amber #a85d00, magenta #b0237a, blue #2f62d9, green #2a7d3a; dark #f0a43a, #f06bb4, #6f9cff, #6fcf7c): a subagent's fork rail, its message nodes and its link. Lane is chosen by a hash of the agent id modulo four. Amber also marks a session waiting for input.

### Neutral
- **Finder Ground** (#e6efed; dark #0f1918): finder and detail card background.
- **Reader Surface** (#fbfcfc; dark #161b1d): reader, inputs, selected row.
- **Raised** (#d5e3e0; dark #22302e): buttons, hover rows, inline code.
- **Ink** (#15201f) and **Muted** (#4b5a58): text; dark #e6eceb and #9fb0ad.
- **Line** (#c6d6d2; dark #2b3937): hairlines, folder lanes, scrollbar thumb.
- **Hit** (#c4ebe5; dark #1d4a44): search match, text selection, target-message halo.
- **User Tint** (#ecf2f1; dark #1d2527): the user's message body.
- **Abandoned Grey** (#8d9a98; dark #66736f): dotted branch lanes and meta nodes.
- **Danger** (#b42318; dark #ff8a80): errors and warnings only.

### Named Rules
**The One Lane Rule.** Teal means the main thread and the user's action. Agent colours never mark actions, and teal never marks an agent.

**The Lane Colour Rule.** Colour that means a subagent must be one of the four lane colours, chosen by id, never by role or status.

## Typography

**Display, Body and Label Font:** the system sans stack (system-ui, Cantarell, Noto Sans). Local fonts only; the CSP allows no external resource.
**Mono Font:** ui-monospace, JetBrains Mono, DejaVu Sans Mono.

**Character:** plain and native. Hierarchy is carried by weight and size, with few sizes in use.

### Hierarchy
- **Title** (700, 22px, 1.2, -0.015em): the session title in the reader header; balanced wrap.
- **Search** (400, 18px): the finder's front-door field.
- **Reading** (400, 16px, 1.55): conversation text; column capped near 50rem.
- **Body** (400 and 700, 14px, 1.45): UI chrome, list titles, tool summaries, agent threads. Folder rows and selected titles are 700.
- **Label** (400, 12px, tabular numerals): dates, counts, paths, ref labels, `who` lines.
- **Code** (13px mono in blocks, 0.88em inline, 12px for tool names and arguments).

### Named Rules
**The Weight Ranks Rule.** Emphasis is bold or a size step, never a colour change or a new family.

**The Tabular Rule.** Dates, counts and timestamps use tabular numerals so columns hold still.

## Layout

Three-column grid: finder (300 to 380px), reader (fluid), detail card (300px, toggled). Below 900px it stacks: finder takes the top 45vh and the card becomes a fixed right panel. The search field is focused at start and the whole app is keyboard-driven.

Spacing is a 2/6/8/16/32 rhythm. The reader has a 64px left gutter that holds the graph: the rail sits at x = 28px, nodes straddle it. Messages keep their own left padding because off-screen messages use content-visibility, which would clip anything drawn outside. Folders in the finder draw a 2px line at x = 12px through their sessions.

## Elevation & Depth

Flat and tonal. Depth comes from ground, surface and raised tones plus 1px hairlines. Shadows exist only for things that float: the selected finder row (`0 1px 3px rgb(0 0 0 / .08)`), the mobile detail card, dialogs (`0 12px 40px rgb(0 0 0 / .28)`) and the toast (`0 8px 24px rgb(0 0 0 / .25)`). All are soft and blurred.

### Named Rules
**The Flat Controls Rule.** Buttons and fields carry no shadow at rest; hover shifts tone, active moves 1px down.

## Shapes

One 4px radius for buttons, fields, code blocks, user bodies and dialogs. Ref labels are square (2px) with a 1px border, like git refs. Graph nodes are circles: hollow ring for a session or message, filled for the user or an open session, a double ring for compaction, a 4px halo in the hit colour for the target message. Lanes are 2px lines; abandoned lanes are dashed (4px on, 4px off). Agent threads fork and merge with 10px rounded elbows.

## Components

### Buttons
- **Shape:** 4px radius, no border.
- **Default:** raised tone (#d5e3e0), 6px 12px padding; hover shifts to Line; disabled is 45% opacity.
- **Primary:** teal fill, white text (dark: teal-dark with near-black text), bold, 7px 16px. Hover mixes 14% ink into the teal. The Resume action is the only one.
- **Icon button:** transparent, 6px padding, outline SVG icons at 18px; an active favorite fills its star.
- **Link-style:** teal underlined text without background.

### Search and fields
- **Style:** reader-surface fill, 1px line border, 4px radius. The main search is 18px with a transparent 2px border that turns teal on focus (no outline).
- **Focus elsewhere:** 2px teal outline, 2px offset.

### Finder tree
- **Folder row:** bold, chevron rotating 90deg when open, tabular count, and a 3px mix bar of its sessions.
- **Session row:** a 10px node on the folder lane (hollow, filled when open in a terminal), title, right-aligned date, optional sub line and 2-line snippet. Hover is raised; selected is reader-surface with bold title and a 1.25x node.

### Ref labels
- Square 1px-bordered tags in the reader header. The branch ref is mono and teal-outlined; account and pull request are ink on finder ground.

### Conversation graph (signature)
- Main rail: 2px teal. Speaker change draws a 12px node (filled for user). Continuation messages draw none. Meta messages use an 8px grey dot.
- Subagents: a collapsed tool summary and a coloured link; opened, the thread gets its own rail with elbows forking in and merging out. Nested threads shift the elbows 16px left.
- Abandoned: content at 60% opacity, a dashed grey lane 16px right of the main rail.
- Compaction: a double-ring node on the rail with a muted 12px label.
- Tool and thinking blocks are `details`: muted summary row, mono tool name in bold, 1px left rule on the body. Error names are danger; messages between agents use teal.

### Session map and jumps
- **Map:** a 40px strip on the reader's right edge, finder-ground fill, a 2px line rail. Items sit by message index: the user's messages are 14px teal bars (24px when hovered or current, clickable), subagents 7px squares in their lane colour, compactions double rings in Abandoned Grey. A 24px teal-tinted zone marks the message being read.
- **Tip:** on hover, an ink card left of the strip with the message number, time and first 140 characters.
- **Jumps:** a floating column bottom-right of the reader: start, previous message, `i/n` count, next message, end; 36px icon buttons on a reader-surface card with a 1px line border and the toast's soft shadow.

### Dialogs and toast
- Dialog: reader surface, 24px padding, 4px radius, 30rem (export 44rem), backdrop rgb(10 12 15 / .45). Toast: ink fill with surface text, bottom centre.

### Motion
- State changes only: .15s ease-out on button tone and chevron, .18s on node fill and scale. All animation and transition is disabled under reduced motion.

## Do's and Don'ts

### Do:
- **Do** draw anything that has structure (agents, branches, compaction) as a lane or node on the graph.
- **Do** keep the Resume button the single teal-filled control in the reader header, with its destination stated beside it.
- **Do** use the tokens in `app.css` custom properties for both themes; add new colours for both light and dark together.
- **Do** keep text on Ground, Surface and Raised at AA contrast; Muted is the lowest allowed text tone.
- **Do** put new nodes inside the message's own padding, not outside it.

### Don't:
- **Don't** use chat bubbles, a grey sidebar or a lone blue primary button.
- **Don't** add a fifth lane colour or reuse teal for an agent.
- **Don't** add a second radius, gradients on controls, or shadows on resting controls.
- **Don't** use mono for prose, or load a web font.
- **Don't** use an external resource of any kind; the CSP forbids it.

## Not canonized

The favorite marker in a finder row is a text glyph (star character) rather than an SVG icon like the others. It is a build defect, not a house pattern; new icons are inline SVG outlines.
