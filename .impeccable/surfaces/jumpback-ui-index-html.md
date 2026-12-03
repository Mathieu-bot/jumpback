---
version: 1
slug: "jumpback-ui-index-html"
primary_target: "jumpback/ui/index.html"
related_targets: ["jumpback/ui/app.css","jumpback/ui/render.js","jumpback/ui/app.js"]
---

# Surface: Jumpback window (switcher + reader)

Mode: Operate. Audience and jobs: see PRODUCT.md (coming back and rereading, equal). Build path: code-led.

## Direction contract

THESIS: The session's shape is visible at a glance: the conversation is drawn on a commit-graph rail, main thread as one teal line, each subagent forking onto its own coloured lane and merging back, abandoned branches as dotted side lanes, compactions as ring nodes. Refuses the category default: grey sidebar, chat bubbles, one blue button.

OWN-WORLD: Teal main lane (the icon's teal) also tints the finder pane, so the shell sits on the main line's colour; a cool near-white reader (dark: teal-black finder, graphite reader). Lane colours amber, magenta, blue, green for agents; dotted grey for abandoned. One 4px radius, flat controls, square git-style ref labels (branch in mono, PR, account), three type sizes, rank by weight. System sans; mono only for code, branch names and tool arguments.

STORY: Type a word, arrows move through sessions; the selected one shows its snippet and refs; the reader shows where agents ran and what was abandoned before reading a line; Enter goes back in, the destination (terminal, account, folder) stated beside the button.

FIRST VIEWPORT: Left 380px teal-tinted finder: 18px search field at top, filters row, list grouped by project with a lane node per session and right-aligned tabular dates; the selected row expands with snippet and refs; an open session shows a filled node and its live state. Right: reader header with 24px title, ref labels, the teal Reprendre button and its destination line, secondary buttons; below, the conversation with the graph gutter at the left edge.

FORM: Commit graph (git log --graph), position 1 on the ordered list, chosen by the user as IMPECCABLE'S PICK over the dealt direction 3; seed:81e652035a303e60.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved

- None.
