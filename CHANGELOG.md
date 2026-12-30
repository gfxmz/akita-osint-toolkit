# Changelog

## 0.1-alpha.1 — 2026-12-30

The first AKITA release under its own version numbering: the successor of C.A.T. (Cyberuniverse Analysis Tool) v8.73 on a new engine (local Python engine + LibreWolf extension).

- Engine: cases, SHA-256 content-addressed evidence, LogVault with a hash chain, RFC 3161 timestamps, Markdown notes, a tool Runner with isolation (Windows Job Object) and direct/proxy/Tor routes.
- 59 tools: 28 built-in (counterparts of C.A.T. modules), gfxmz collectors at pinned commits, 15 open-source tools from awesome-osint-repos in separate environments with pinned versions.
- Investigation process following the Berkeley Protocol: plan, reconnaissance, triage, collection, preservation, verification (A–F/1–6 grades), analysis, report; the case Board; a report with the course of the investigation.
- HUB in LibreWolf: C.A.T. modules home page, stages in the top bar with stage tools, left menu, Ctrl+K palette, PageLab, map, relation graph, Notebook (CodeMirror), watches.
- CLI with full HUB feature parity (parity test) and the full-screen `akita tui` mode.
- The whole project (code, user interface, data catalogs, documentation) is in English. Data and boards created by the Polish-language development builds are migrated automatically (`core.migrate_home`, `board.migrate_board`).

Development builds 9.0.0-alpha.1 – 9.0.0-beta.6 are described in `plans/README.md`.
