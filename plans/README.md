# AKITA — master plan

AKITA — Advanced Kit for Intelligence & Threat Analysis. Successor of C.A.T. (Cyberuniverse Analysis Tool) v8.73.0 (Brave), which remains a separate, frozen reference project (outside this repository). Architecture decisions: `docs/explanation/design-decisions.md`.

## System shape

```
LibreWolf: AKITA HUB extension (TypeScript)  ──native messaging──┐
                                                                  ▼
             AKITA Engine (Python, local): cases, evidence, LogVault,
             .md notes, tool registry (Runner), source plugins
                                                                  ▲
              akita (CLI) · akita shell · akita tui ──────────────┘
```

## Milestones

| MS | Scope | Status |
|---|---|---|
| KM1 | Engine core (cases, evidence store, LogVault, notes, CLI), native messaging host, HUB skeleton, Runner, installer and CI | done |
| KM2 | HUB in TypeScript, Job Object and routes, IPScope in the engine, RFC 3161 | done |
| KM3 | 28 built-in tools (people, web, companies, geo, media, report), relation graph, case report | done |
| KM4 | Map, watches, PageLab, AIS, Notebook on CodeMirror 6; investigation process (Board, stages, triage, verification), CLI parity, TUI | done |
| KM5 | Content: note on the C.A.T. origin and the reasons for the changes, user documentation, GitHub repository, English translation | in progress |
| KM6 | Analysis layer: HypoLab (ACH), IncidentLab (DISARM/STIX), report templates, playbooks; Meridian (GeoCLIP), Fonoskop (audio) | planned |
| KM7 | Linux, then macOS; hard network blocking for the `none` route; 1.0 release | planned |

## Principles

- The engine is the single source of truth about the case, evidence, notes and the activity register.
- Every evidential action goes to LogVault together with the tool, version, parameters and result hash.
- No open network ports and no telemetry; network access only on user request.
- The Runner executes only registered tools, with parameters checked against a schema, never raw text in a shell.
- New TypeScript code uses `strict` mode.
- Minimal dependencies, locked versions, SBOM, signed tags.

## Development builds (9.0.0-alpha/beta numbering continuing C.A.T.; replaced on 2026-12-30 by AKITA 0.1-alpha.1)

### 9.0.0-alpha.1 — 2026-12-29

- Engine + CLI; native messaging host (HKCU: LibreWolf + Mozilla), `akita shell`.
- AKITA HUB (Case, Evidence, LogVault, Notebook, Tools, Console, context menu) in JS.
- Runner (allow-list, no shell, timeout, result = evidence + LogVault); built-in dns, rdap, crtsh, headers.
- install.ps1, CI (tests + XPI as artifact).

### 9.0.0-alpha.3 — 2026-12-29

- HUB in TypeScript (strict, noUncheckedIndexedAccess), typed RPC protocol (types.ts), esbuild, dependencies pinned in package-lock.json.
- Runner: Windows Job Object (memory/process limits, tree kill), timeout watchdog, direct/proxy/tor/none routes with availability checks, SOCKS5 with proxy-side DNS, PySocks in venvs.

### 9.0.0-alpha.4 — 2026-12-29

- C.A.T. module catalog as the HUB home screen; generator tools/gen_catalog.py.
- RFC 3161: dependency-free DER request, nonce, OpenSSL verification, timestamping of the LogVault head, files and manifests (tsa_auto).

### 9.0.0-alpha.5 — 2026-12-29

- Greyscale HUB look; AKITA icon and logo (assets/).
- IPScope in the engine (9 keyless sources + 3 with a key, findings + relations) and traceroute.

### 9.0.0-beta.1 — 2026-12-30 (first complete build)

- 28 built-in tools in the akita.t package, all registered in tools.json and checked on live data.
- Case relation graph (case.graph from relations fields, force-directed SVG layout) and MD + HTML case report.
- Services tab (219 services from 15_CAT_EXTERNAL) and Browser tab (TabLab, Crumbs, containers instead of Personas).
- Fix: the VAT white list API moved on 2026-10-15 to wykazpodatnikowvat.mf.gov.pl/api.
- Tests: 52 (incl. 20 offline tests of built-in tools); web-ext lint 0/0/0.

### 9.0.0-beta.2 — 2026-12-30

- Map: Leaflet 1.9.4 bundled (no CDN), CARTO Dark Matter base map, points and Traceroute route.
- Traceroute hops with AS, operator, country and coordinates; relations between hops.
- Watches (alarms + notifications): re-running a tool, row diff, case journal entry.
- "Analyse selection" and "Trace link" menu items.
- Bazar: OLX returns HTTP 403 for requests from outside the browser; watching listings needs an in-tab script.

### 9.0.0-beta.3 — 2026-12-30

- Tests: 54 engine unit tests, PageLab in jsdom, E2E 29/29 tools through the Runner, graph with 400 nodes / 470 edges, LogVault and evidence consistent.
- Fixes after E2E: GLEIF full-text search (former names), account limit in the graph, Traceroute detects anycast/CDN (RTT vs distance).
- PageLab: page analysis from the context menu, pivots on tracking IDs, Page tab.

### 9.0.0-beta.4 — 2026-12-30

- AIS: Digitraffic without a key (Finnish waters), aisstream.io with a key (own WebSocket client on the standard library), flag from MMSI with flags of convenience, ship type.
- Tool HTTP client supports gzip responses.
- Notebook on CodeMirror 6 (grey theme, wikilinks, Ctrl+S, Ctrl+F); xterm.js dropped, because the console runs engine commands, not a PTY shell.

### 9.0.0-beta.5 / beta.6 — 2026-12-30

- Investigation process UI (Berkeley Protocol), Board, triage, verification cards, Ctrl+K palette; 15 tools from awesome-osint-repos; CLI parity and the TUI.

## AKITA 0.1-alpha.1 (2026-12-30)

The first release under its own numbering. Development builds 9.0.0-alpha.1 to 9.0.0-beta.6 (numbering continuing C.A.T. v8.73) are the history of this release.

- Interface following the investigation process (Berkeley Protocol): C.A.T. modules home page, stages 0–7 in the top bar with stage tools, Board, triage, verification cards, Ctrl+K palette.
- AKITA CLI with HUB parity and the full-screen `akita tui` mode.
- 59 tools (incl. 15 from awesome-osint-repos), catalog of 425 open-source repositories.
- Whole project translated to English, with automatic migration of data from the Polish development builds.
- Next: Linux and macOS, analysis layer (KM6).
