# CLI quickstart

Everything the HUB does is available in the terminal: the `akita` command, the `akita shell` console and the full-screen `akita tui`.

## What you will learn

The basic commands, machine-readable output, and the three terminal modes.

## Before you start

The engine is installed ([Install on Windows](install.md)). The HUB is not needed.

## Steps

### Commands

```test
akita --help
akita case new "CLI practice"
akita case list
akita case show
akita status
```

Commands are grouped: `case`, `plan`, `task`, `pin`, `triage`, `evidence`, `verify`, `log`, `stamp`, `note`, `tool`, `secret`, `graph`, `report`, `sources`, `suggest`, `host`. The full list is in the [CLI reference](../reference/cli.md); `akita <group> --help` shows the options of a group.

The active case is remembered between commands. Switch with `akita case use <slug>`.

### JSON output

`--json` comes before the group and works for every command:

```test
akita --json case show
akita --json tool list
```

Use it in scripts; for example, PowerShell can read it with `ConvertFrom-Json`.

### Exit codes

| code | meaning |
|---|---|
| 0 | success |
| 1 | error (message on stderr, prefixed `akita:`) |
| 2 | a `verify` command found a problem (evidence, chain, timestamps) |
| 3 | `akita tool run` finished with a non-zero tool exit code |

### Running tools

```
akita tool info rdap                       # parameters, routes, secrets
akita tool run rdap example.com            # foreground; first value = first parameter
akita tool start crtsh -p domain=example.com --route tor
akita tool jobs
akita tool status <job>
akita tool result <job> -n 20
```

Parameters: `-p NAME=VALUE`; lists and lines take comma-separated values, files take a path.

### Console and full-screen mode

- `akita shell`: interactive console with history; type commands without the `akita` prefix.
- `akita tui`: full-screen interface (Textual) with the tabs Board, Suggestions, Triage, Verification and Log, and a command field (Ctrl+K). Keys: 1–4 switch tabs, r refreshes, q quits. Commands in the field: `task <title>`, `done <id>`, `run <id>`, `triage <url>`, `collect <id> <reason>`, `reject <id> <reason>`, `pin <text>`, `hypothesis <text>`, `question <text>`, `verify <sha> B2 verified`, `report`. Any other text is treated as a lead.

## What you have now

A practice case and the commands to work with it without the browser.

## Next steps

- [Your first case](first-case.md) shows each stage in the CLI.
- [CLI reference](../reference/cli.md).
