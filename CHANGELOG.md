# Changelog

## 0.1-alpha.1 — 2026-12-30

The first AKITA release under its own version numbering: the successor of C.A.T. (Cyberuniverse Analysis Tool) v8.73 on a new engine (local Python engine + LibreWolf extension).

- Engine: cases, SHA-256 content-addressed evidence, LogVault with a hash chain, RFC 3161 timestamps, Markdown notes, a tool Runner with isolation (Windows Job Object) and direct/proxy/Tor routes.
- 59 tools: 28 built-in (counterparts of C.A.T. modules), gfxmz collectors at pinned commits, 15 open-source tools from awesome-osint-repos in separate environments with pinned versions.
- Investigation process following the Berkeley Protocol: plan, reconnaissance, triage, collection, preservation, verification (A–F/1–6 grades), analysis, report; the case Board; a report with the course of the investigation.
- HUB in LibreWolf: C.A.T. modules home page, stages in the top bar with stage tools, left menu, Ctrl+K palette, PageLab, map, relation graph, Notebook (CodeMirror), watches.
- CLI with full HUB feature parity (parity test) and the full-screen `akita tui` mode.
- The whole project (code, user interface, data catalogs, documentation) is in English. Data and boards created by the Polish-language development builds are migrated automatically (`core.migrate_home`, `board.migrate_board`).

### Documentation

- Documentation is part of the product: one `docs/` source (Diátaxis) shown on GitHub, in the HUB (**Documentation** tab with tree, search and page headings; **?** buttons on stages and tools; Ctrl+K "Docs") and in the terminal (`akita docs`, `akita docs <topic>`, `akita docs search`, F1 in `akita tui`).
- Getting started (install, first case, interface tour, CLI quickstart), eight stage pages, 11 how-to guides, explanation (methodology, chain of custody, architecture, security model, ethics and law, from C.A.T. to AKITA) and project pages.
- `tools/build_docs.py` generates the reference (59 tool pages with hand-written interpretation, CLI, RPC, services, modules, repositories), stage tool tables, changelog and licence list, the search index and the table of contents; checks internal links (`--external` for external ones).
- Tests: coverage of tools, CLI commands and RPC methods, executed `test` examples, `akita docs`, TUI F1, the Documentation tab in jsdom and in LibreWolf; CI job for external links.
- `docs/PROCESS.md` and `docs/TOOLS.md` were split into the new pages; `SECURITY.md` added.

Development builds 9.0.0-alpha.1 – 9.0.0-beta.6 are described in `plans/README.md`.
