# Contributing

**English** · [Français](CONTRIBUTING.fr.md)

## The project's rule: the spec comes first

A new or changed behavior goes **first** into [docs/spec.md](docs/spec.md) (in French), then into the tests, then into the code.
A PR that changes a behavior without touching the spec will be sent back to it.

**You can contribute without writing code:**
- challenge a design choice (A1 to A19) in an issue;
- test the app on your distribution, desktop and terminal, then fill in the compatibility table in the README;
- report a Claude Code version whose file format changed ([docs/claude-code-format.md](docs/claude-code-format.md));
- find a rule whose test does not check what the rule says.

Issues and PRs in English or French are both welcome.

## What we expect from the code

Clean code is code that someone else, or an AI, can **understand, change and test without fear**.
Each principle below is justified by what it costs to change the code later.

| Principle | Here |
|---|---|
| **Naming** | In English, names that say what they mean: `sessions_seen_by(config)`, not `get_data()`. When possible, a core function is named after the rule it implements. |
| **Splitting** | One function = one step: read a line, build a session, build the tree, prepare a resume. |
| **Controlling side effects** | `core/` computes, `shell/` acts ([decision 002](docs/decisions/002-coeur-pur-coque-fine.md)). `core/` imports no module with side effects, and a test checks it. |
| **Preferring immutability** | `@dataclass(frozen=True)`, tuples. The UI displays values; it does not modify them. |
| **Handling errors** | At the boundaries. The core returns `Unreadable`, `Ignored` or `Refusal(reason)` rather than raising. No error is silently swallowed. |
| **Avoiding duplication** | One terminal table, one line reader, one place that starts a process. |
| **Testing first** | Before changing or cleaning up code, protect it with tests. A critical rule always has its buggy variant. |

## Check before opening a PR

```sh
make check    # tests, property tests, static checks (core imports, forbidden HTML APIs, external URLs)
```

The same suite runs on GitHub for every pull request.

## Publishing a release

1. In a pull request, set the new `version` in `pyproject.toml` and merge it.
2. Tag main with that version and push the tag: `git tag v0.1.2 && git push origin v0.1.2`.
3. The [release workflow](.github/workflows/release.yml) does the rest: it builds `jumpback.deb` ([packaging/build-deb.sh](packaging/build-deb.sh)), installs and starts it on Debian 12, Ubuntu 22.04 and Ubuntu 24.04, then publishes the release with the .deb attached.
   - The notes start with the install section from [packaging/release-notes.md](packaging/release-notes.md), followed by the list of merged pull requests.
   - To highlight what is new, edit the release on GitHub afterwards.

The website's download button always points to the latest release, so it never needs updating. The website itself lives in [site/](site/) and is deployed by [pages.yml](.github/workflows/pages.yml) on every change to main.

The Python dependency versions used by CI and bundled in the .deb are pinned in one place: [packaging/requirements.txt](packaging/requirements.txt).

To try the package locally: `sh packaging/build-deb.sh`, then `sudo apt install ./dist/jumpback.deb`.
