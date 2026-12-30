# Architecture

How the engine, the HUB and the CLI fit together, and where data and processes live.

## Summary

One local Python engine holds all logic and data. Two interfaces use it: the HUB extension in LibreWolf (through native messaging) and the `akita` command line (directly). External tools run as separate processes under the Runner. Nothing listens on a network port.

```
 LibreWolf                                   Terminal
 ┌──────────────────────────────┐           ┌──────────────────────────┐
 │ HUB tab (hub.ts, docs.ts …)  │           │ akita (cli.py)           │
 │        │ runtime messages     │           │ akita shell / akita tui  │
 │ background.ts (watches, menu)│           └────────────┬─────────────┘
 └────────┼─────────────────────┘                        │ Python calls
          │ native messaging: stdin/stdout,              │
          │ 4-byte length + UTF-8 JSON                    │
 ┌────────▼──────────────────────────────────────────────▼─────────────┐
 │ engine: akita.host → dispatch → core.Engine, board.Board, runner     │
 │   akita.db (cases, log = LogVault, evidence)  evidence/  notes/      │
 │   board/  runs/  jobs/  settings.json         (AKITA_HOME)           │
 └────────┬─────────────────────────────────────────────────────────────┘
          │ subprocess, no shell, Windows Job Object, route env
 ┌────────▼───────────────────────────┐
 │ Runner tools: akita.t / akita.builtin (built in)                     │
 │               tools/<repo>-<commit>/ , tools/pypi-<pkg>-<ver>/ (venv) │
 └────────────────────────────────────┘
```

## Discussion

### Engine

`engine/akita/` (ADR-003, ADR-007). The core uses only the Python standard library.

| module | role |
|---|---|
| `core.py` | paths (`AKITA_HOME`), SQLite schema, cases, evidence store, LogVault, notes, legacy migration |
| `board.py` | Board model and the eight stages: plan, tasks, pins, triage, verification cards, current stage |
| `runner.py` | allow-list, installation (pinned commit or PyPI version, own venv), runs and background jobs, manifests |
| `sandbox.py` | Windows Job Object: kill on close, memory and process limits |
| `net.py` | routes `direct`, `proxy`, `tor`, `none`; settings |
| `secrets.py` | Windows Credential Manager (`AKITA/<group>/<NAME>`) |
| `tsa.py` | RFC 3161 requests and verification |
| `preview.py` | result tables from CSV/JSON/JSONL run files |
| `ipscope.py`, `t/*.py`, `builtin.py` | built-in tools |
| `host.py` | native messaging host: framing and the RPC dispatcher |
| `cli.py`, `cli_process.py`, `shell.py`, `tui.py`, `docs.py` | terminal interfaces and documentation |

### HUB

`extension/hub/` (ADR-002, ADR-004 to ADR-006): one Manifest V3 extension for LibreWolf, TypeScript in strict mode, built by a custom esbuild script without a framework. The HUB page (`hub.html`) sends RPC requests through the background script to the native host. The background script also owns the context menu and the watches (browser alarms).

### Native messaging

LibreWolf starts the host (`akita-host.bat` → `python -m akita.host`) when the extension connects; the manifest `com.akita.engine.json` allows only `hub@akita-cat`. Messages are framed as a 4-byte length and UTF-8 JSON: `{"id", "method", "params"}` → `{"id", "ok", "result" | "error"}`. Limits: 64 MiB in, 1 MiB out. Method list: [RPC reference](../reference/rpc.md). The `cli.exec` method runs CLI commands for the HUB console, except `shell` and `host`.

### Parity

Every engine method available to the HUB has a CLI command. The map is `PARITY` in `cli_process.py`; `ParityTest` fails when a HUB feature has no CLI counterpart. Exceptions are browser features: tabs, cookies, containers, the page context menu, and (for now) watches.

### Runner

A run:

1. validates every parameter against its pattern or choices;
2. builds argv from the allow-list template, with no shell;
3. prepares the environment: route variables, secrets from the Credential Manager, UTF-8;
4. starts the process in a Job Object (default 4 GB memory, 64 processes; per-tool `limits`), in `runs/<case>/<job>/`;
5. on exit (or timeout, cancellation) adds every output file as evidence, writes `_manifest.json`, stores it as evidence and writes `tool.run` to LogVault; optionally timestamps the manifest.

Background jobs (`start`) survive the browser and the terminal; their state is in `jobs/<id>.json`. A job whose process has disappeared is marked as failed.

### Documentation

`docs/` is the single source. `tools/build_docs.py` generates the reference from the code, copies the pages to the HUB package and to the engine package, and builds the search index. The HUB renders them with `md.ts` (no `innerHTML`), the CLI with `docs.py`.

## Primary sources

- Native messaging in Firefox-based browsers: <https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/Native_messaging>
- Windows Job Objects: <https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects>
- Design decisions: [ADR list](design-decisions.md)
