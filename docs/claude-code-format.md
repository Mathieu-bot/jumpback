# What Jumpback reads from Claude Code

**English** · [Français](claude-code-format.fr.md)

Claude Code's session format **is not documented** and changes without notice.
It is the project's main risk. This page lists everything the app relies on,
where it was seen, and **what breaks if it changes**. When a Claude Code update
breaks something, start here.

Statuses:
- **observed**: seen on Claude Code 2.1.326 to 2.1.334 (Linux);
- **documented**: from `claude --help` or the [official documentation](https://code.claude.com/docs/en/sessions) (checked on 2026-12-03);
- **assumed**: not checked yet.

IDs such as R4 or C10 refer to the [spec](spec.md) (in French).

## Files

| Item | Location | Status | Used by | If it changes |
|---|---|---|---|---|
| Configuration | `~/.claude` by default, otherwise `$CLAUDE_CONFIG_DIR` ([environment variables](https://code.claude.com/docs/en/env-vars)) | documented | C1 | Configurations not found; they can be added by hand |
| Configuration file | `$CLAUDE_CONFIG_DIR/.claude.json` when the variable is set, **otherwise `~/.claude.json`** (both can exist and differ) | observed | R4 | Resume under the wrong account |
| Account of a configuration | `oauthAccount.accountUuid` in the file above | observed | A4, R4 | Accounts named after their folder |
| Sessions | `projects/<encoded path>/<sessionId>.jsonl`; the encoded path is the working directory with every non-alphanumeric character replaced by `-`, cut at 200 characters and followed by a hash when longer | documented ([sessions](https://code.claude.com/docs/en/sessions)) | R6, C2 | No session found any more. The app reads the folder from the `cwd` field, never from this name |
| Retention | Claude Code deletes files older than `cleanupPeriodDays`: **30 days by default**, minimum 1 | documented ([.claude directory](https://code.claude.com/docs/en/claude-directory)) | C9 | Deleted sessions leave the list: the index forgets files that are gone (C9) |
| Shared `projects/` | can be a symbolic link shared by several configurations | observed | R6 | — (already handled) |
| Subagents | `projects/<…>/<sessionId>/subagents/agent-<id>.jsonl` and `agent-<id>.meta.json` (`agentType`, `description`, `toolUseId`, `spawnDepth`, `model`) | observed | C6 | Subagents shown at the end of the session, "not attached"; nothing wrong is shown |
| Open sessions | `<config>/sessions/<pid>.json`: `pid`, `sessionId`, `cwd`, `procStart` (= field 22 of `/proc/<pid>/stat`), `startedAt`, `status` (`busy`…), `statusUpdatedAt` | observed (2.1.334) | R5, C5, A17 | **R5 no longer protects.** Fallback: look for a `claude --resume <id>` process, less reliable |

## Session lines (JSON Lines, one line = one object with a `type`)

| `type` | Fields used | Status | Used by |
|---|---|---|---|
| `user`, `assistant` | `message`, `cwd`, `timestamp`, `gitBranch`, `isSidechain`, `uuid`, `parentUuid`, `version` | observed | conversation, C2 |
| `user` (a subagent's tool result) | `toolUseResult.agentId` | observed | C6 |
| `assistant` | `message.content[]`: `text`, `thinking`, `tool_use`; `message.model`; `message.stop_reason` | observed | conversation, A17, C15 |
| `user` | `message.content`: text, or `text`, `tool_result`, `image` (`source.media_type`, `source.data` in base64) | observed | conversation, C14 |
| `system` | `content`, `subtype`, `timestamp` | observed | conversation (collapsed) |
| `session-owner` | `accountUuid` | observed | A4, A8 |
| `ai-title` | `aiTitle` | observed | title |
| `agent-name` | `agentName` | observed | title (wins when set) |
| `pr-link` | `prUrl`, `prNumber`, `prRepository` | observed | links to pull requests |
| `cost-state` | `totalCostUSD`, `modelUsage`, `totalDuration` | observed | C15 |
| `continued-in` | `continuedInSessionId` | observed | C15 |
| `last-prompt` | `leafUuid` | observed | — (the thread is computed from the last message) |
| `system`, subtype `compact_boundary` | `logicalParentUuid` (`parentUuid` is empty) | observed | A16, C13 |
| `user`, text starting with a tag | `<command-name>`, `<command-args>`; `<local-command-stdout>`, `<local-command-caveat>`, `<bash-input>`, `<task-notification>`…; `isMeta`; `<pasted_content>` | observed | what the reader can hide: a command is Claude Code's own when its output or a `system` line follows it |
| all others (about 20 types: `attachment`, `api-request`, `mode`…) | — | observed | skipped and counted (C7) |

## What is not in the files

- **A pending permission request** is not written to the session: only the registry's `status` can reflect it; without it, the "Waiting for you" state (A17) is a heuristic.
- **Several children for one parent** are common (parallel tool calls): only those with no tool link to the main thread are a real branch (A16). Measured: 2% of messages are off the thread, 92% of them parallel tool results.

## Commands

| Command | Status | Used by | If it changes |
|---|---|---|---|
| `claude --resume <sessionId>`, started in the project folder | documented ([sessions](https://code.claude.com/docs/en/sessions)): it works from any folder; the ID is looked up in the current project, then in all the others. Jumpback still starts it in the project folder: Claude works there, the terminal stays there afterwards (A9), and older versions only looked in the current project | R4 | Resume fails: the command to copy stays on screen |

## Adding a tested version

1. Run `scripts/format-report` (or `scripts/format-report <configuration folder>`). It lists the `type`s and fields it finds, **without any content**, and only reads.
2. Compare with the tables above.
3. Open an issue with the report, or a pull request that updates this page (both languages) and the test corpus.
