---
name: Jumpback
description: A desktop switcher over Claude Code history, drawn as a commit graph.
colors:
  lane-teal: "#0b7a6f"
  lane-teal-dark: "#3cc9b8"
  frame: "#edf3f1"
  sheet: "#ffffff"
  raised: "#f3f6f5"
  active: "#e1eae7"
  ink: "#131615"
  muted: "#55605d"
  line: "#dfe6e4"
  rule: "#ecf0ef"
  control: "#c6d0cd"
  primary: "#161a19"
  hit: "#cdeee8"
  lane-off: "#8d9794"
  danger: "#b42318"
  lane-amber: "#a85d00"
  lane-magenta: "#b0237a"
  lane-blue: "#2f62d9"
  lane-green: "#2a7d3a"
  dark-frame: "#0d0f0f"
  dark-sheet: "#161818"
  dark-raised: "#1f2222"
  dark-ink: "#ececeb"
  dark-muted: "#a6adab"
  dark-line: "#282c2b"
  dark-primary: "#f2f4f3"
typography:
  title:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.015em"
  search:
    fontFamily: "system-ui, Cantarell, Noto Sans, sans-serif"
    fontSize: "16px"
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
  chip: "4px"
  base: "6px"
  card: "8px"
  sheet: "16px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "16px"
  lg: "32px"
  gutter: "64px"
components:
  button:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "4px 12px"
  button-hover:
    backgroundColor: "{colors.raised}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "#ffffff"
    rounded: "{rounded.base}"
    padding: "4px 16px"
  search-field:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    typography: "{typography.search}"
    rounded: "{rounded.base}"
    padding: "0 12px"
  ref-label:
    textColor: "{colors.ink}"
    rounded: "{rounded.chip}"
    padding: "0 7px"
  user-body:
    backgroundColor: "{colors.raised}"
    rounded: "{rounded.card}"
    padding: "10px 14px"
---

# Design System: Jumpback

## Overview

**Creative North Star: "The Commit Graph"**

A Claude Code session is drawn the way `git log --graph` draws history. The main conversation is one teal lane. Each subagent forks off onto its own coloured lane and merges back. Abandoned branches run as dotted grey side lanes. A compaction is a ring node across the lane. The shape of a session reads before a single line of it does.

The shell is a framed sheet. The finder and the session card sit on a frame tinted one low-chroma step from the lane's teal; the reader is a white sheet inset 8px in it, with a 1px edge, 16px corners and no shadow. In dark the frame is near-black and the sheet one neutral step lighter. Chrome stays grey: the colour on screen is the graph. It is a tool opened many times a day for seconds, so it is dense, quiet and keyboard-first.

**Key Characteristics:**
- Teal is the main lane, selection and focus. The one action is ink and carries the ⏎ mark.
- Four fixed agent lane colours (amber, magenta, blue, green), stable per subagent id.
- Flat: depth from one tone step (frame to sheet) and 1px lines.
- System sans for everything; mono only for code, branch names, paths and tool arguments.
- Light and dark follow the system, with a manual override.

## Colors

A teal main lane over near-neutral surfaces, with four lane colours reserved for subagents.

### Primary
- **Main Lane Teal** (#0b7a6f light, #3cc9b8 dark): the main conversation rail, session nodes, links, focus ring, current search match, the branch label's node, the "Working" pill tint.
- **Action Ink** (#161a19; dark #f2f4f3): the primary button and a checked filter chip.

### Secondary
- **Agent Lanes** (amber #a85d00, magenta #b0237a, blue #2f62d9, green #2a7d3a; dark #f0a43a, #f06bb4, #6f9cff, #6fcf7c): a subagent's fork rail, its message nodes and its link. Lane is chosen by a hash of the agent id modulo four. Amber also tints the "Waiting for you" pill.

### Neutral
- **Frame** (#edf3f1; dark #0d0f0f): window ground, finder, session card.
- **Sheet** (#ffffff; dark #161818): reader, inputs, buttons, selected row.
- **Raised** (#f3f6f5; dark #1f2222): the user's message, code, button hover.
- **Active** (#e1eae7; dark #252a29): row and chip hover.
- **Ink** (#131615) and **Muted** (#55605d): text; dark #ececeb and #a6adab.
- **Line** (#dfe6e4), **Rule** (#ecf0ef), **Control** (#c6d0cd): sheet edge and block borders, inner dividers, field and button borders.
- **Hit** (#cdeee8; dark #1d4a44): search match, text selection, target-message halo.
- **Abandoned Grey** (#8d9794; dark #6c7572): dotted branch lanes and meta nodes.
- **Danger** (#b42318; dark #ff8a80): errors and warnings only.

### Named Rules
**The One Lane Rule.** Teal means the main thread and where you are (selection, focus). Agent colours never mark actions, and teal never marks an agent.

**The Lane Colour Rule.** Colour that means a subagent must be one of the four lane colours, chosen by id, never by role or status.

**The No Violet Rule.** Account dots and syntax colours avoid violet and indigo.

## Typography

**Display, Body and Label Font:** the system sans stack (system-ui, Cantarell, Noto Sans). Local fonts only; the CSP allows no external resource.
**Mono Font:** ui-monospace, JetBrains Mono, DejaVu Sans Mono.

**Character:** plain and native. Hierarchy is carried by weight and size, with few sizes in use.

### Hierarchy
- **Title** (700, 22px, 1.2, -0.015em): the session title in the reader header; balanced wrap.
- **Search** (400, 16px): the finder's front-door field.
- **Reading** (400, 16px, 1.55): conversation text; column capped near 50rem.
- **Body** (400 and 600, 14px, 1.45): UI chrome, list titles, tool summaries, agent threads. Folder rows and selected titles are 600.
- **Label** (400, 12px, tabular numerals): dates, counts, paths, ref labels, `who` lines.
- **Code** (13px mono in blocks, 0.88em inline, 12px for tool names and arguments).

### Named Rules
**The Weight Ranks Rule.** Emphasis is bold or a size step, never a colour change or a new family.

**The Tabular Rule.** Dates, counts and timestamps use tabular numerals so columns hold still.

## Layout

Three-column grid: finder (300 to 380px), reader sheet (fluid, 8px inset), session card on the frame (292px, toggled). Below 900px it stacks: finder takes the top 45vh and the card becomes a fixed right panel. The search field is focused at start and the whole app is keyboard-driven.

Spacing is a 2/6/8/16/32 rhythm. The reader has a 64px left gutter that holds the graph: the rail sits at x = 28px, nodes straddle it. Messages keep their own left padding because off-screen messages use content-visibility, which would clip anything drawn outside. Folders in the finder draw a 2px line at x = 13px through their sessions.

## Elevation & Depth

Flat. Depth comes from the frame-to-sheet tone step and 1px lines. Shadows exist only for things that float: the jump column, the narrow-window session card, dialogs, the map tip and the toast.

### Named Rules
**The Flat Controls Rule.** Nothing at rest casts a shadow; hover shifts tone and border, active moves 1px down.

## Shapes

Radii step by size: 4px labels, 6px controls, 8px blocks (rows, code, user message), 16px the sheet and dialogs. Filter chips and state pills are fully round. Graph nodes are circles: hollow ring for a session or message, filled for the user or an open session, a double ring for compaction, a 4px halo in the hit colour for the target message. Lanes are 2px lines; abandoned lanes are dashed (4px on, 4px off). Agent threads fork and merge with 10px rounded elbows.

## Components

### Buttons
- **Shape:** 32px high, 6px radius, 1px Control border.
- **Default:** sheet fill; hover is Raised with a Muted border; disabled is 45% opacity.
- **Primary:** Action Ink fill, semibold. The reader's Resume button adds the ⏎ mark and is the only primary there.
- **Icon button:** transparent and borderless, outline SVG icons at 18px; an active favorite fills its star.
- **Link-style:** teal underlined text without background.

### Search, fields and filters
- **Search:** 40px, preceded by the product mark (`icon.svg`, 28px). Focus turns the border teal, 2px.
- **Selects:** 30px, own chevron drawn in CSS.
- **Switch filters:** round chips over a real checkbox; checked is Action Ink.
- **Focus elsewhere:** 2px teal outline, 2px offset.

### Finder tree
- **Folder row:** semibold, chevron rotating 90deg when open, a 28px bar of the accounts that worked there, then the count.
- **Session row:** a 10px node on the folder lane (hollow, filled when open in a terminal), title, right-aligned date, optional sub line and 2-line snippet. Hover is Active; selected is a sheet-filled row with a Control border, semibold title and a 1.25x node. Open sessions carry a state pill.

### Ref labels
- 4px, 1px-bordered tags in the reader header. The branch ref is mono with a small teal node before it.

### Conversation graph (signature)
- Speakers: the user's message sits in a lane-tinted block (11% teal) under a teal name with a person icon; Claude's is plain on the sheet under an ink name with a spark icon. Subagent threads keep the neutral block.
- Main rail: 2px teal. Speaker change draws a 12px node (filled for user). Continuation messages draw none. Meta messages use an 8px grey dot.
- Subagents: a collapsed tool summary and a coloured link; opened, the thread gets its own rail with elbows forking in and merging out. Nested threads shift the elbows 16px left.
- Abandoned: content at 60% opacity, a dashed grey lane 16px right of the main rail.
- Compaction: a double-ring node on the rail with a muted 12px label.
- Tool and thinking blocks are `details`: muted summary row, mono tool name in bold, 1px left rule on the body. Error names are danger; messages between agents use teal.

### Session map and jumps
- **Map:** a 40px strip on the sheet's right edge behind a Rule divider, a 2px line rail. Items sit by message index: the user's messages are 14px teal bars (24px when hovered or current, clickable), subagents 7px squares in their lane colour, compactions double rings in Abandoned Grey. A 24px teal-tinted zone marks the message being read.
- **Tip:** on hover, an ink card left of the strip with the message number, time and first 140 characters.
- **Jumps:** a floating column bottom-right of the reader: start, previous message, `i/n` count, next message, end; 32px icon buttons on a sheet card with a Control border and a soft shadow.

### Dialogs and toast
- Dialog: sheet, 24px padding, 16px radius, 1px line, 30rem (export 44rem), backdrop rgb(10 12 15 / .45). Toast: ink fill with surface text, bottom centre.

### Motion
- State changes only: .15s ease-out on button tone and chevron, .18s on node fill and scale. All animation and transition is disabled under reduced motion.

## Do's and Don'ts

### Do:
- **Do** draw anything that has structure (agents, branches, compaction) as a lane or node on the graph.
- **Do** keep the Resume button the single filled control in the reader header, with its destination stated beside it.
- **Do** use the tokens in `app.css` custom properties for both themes; add new colours for both light and dark together.
- **Do** keep text on Frame, Sheet and Raised at AA contrast; Muted is the lowest allowed text tone.
- **Do** put new nodes inside the message's own padding, not outside it.

### Don't:
- **Don't** use chat bubbles, a bordered sidebar column or a lone blue primary button.
- **Don't** add a fifth lane colour or reuse teal for an agent.
- **Don't** add a fifth radius, gradients on controls, or shadows on anything at rest.
- **Don't** use mono for prose, or load a web font.
- **Don't** use an external resource of any kind; the CSP forbids it.
