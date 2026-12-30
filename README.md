# AKITA — Advanced Kit for Intelligence & Threat Analysis

**Version 0.1-alpha.1** · LibreWolf extension + local engine + CLI · Windows (Linux and macOS planned) · GPL-3.0

AKITA is an open-source intelligence (OSINT) toolkit for structured, evidence-preserving online investigations. It was developed as the successor to **C.A.T. — Cyberuniverse Analysis Tool v8.73.0**, a browser extension suite for Brave. AKITA keeps the C.A.T. module catalogue and its collection of OSINT services, but rebuilds everything else: a new engine, a new browser platform, new tools, a command-line interface and an interface organised around the investigation process.

> Status: alpha. The Windows version is complete and tested; Linux and macOS will follow.

---

## Contents

- [Documentation](#documentation)
- [From C.A.T. to AKITA](#from-cat-to-akita)
- [What is new in 0.1-alpha.1](#what-is-new-in-01-alpha1)
- [Investigation process](#investigation-process)
- [Tools](#tools)
- [Installation (Windows)](#installation-windows)
- [Quick start](#quick-start)
- [CLI reference](#cli-reference)
- [Data, security and chain of custody](#data-security-and-chain-of-custody)
- [Repository layout](#repository-layout)
- [Tests](#tests)
- [Credits and licences](#credits-and-licences)

---

## Documentation

The full documentation is in [`docs/`](docs/index.md) and is the same in three places: on GitHub, in the HUB (**Documentation** in the left menu, **?** buttons, Ctrl+K) and in the terminal (`akita docs`, `akita docs <topic>`, `akita docs search <phrase>`, F1 in `akita tui`).

- [Install on Windows](docs/getting-started/install.md) · [Your first case](docs/getting-started/first-case.md) · [CLI quickstart](docs/getting-started/cli-quickstart.md)
- [Investigation stages](docs/process/plan.md) · [Methodology](docs/explanation/methodology.md) · [Chain of custody](docs/explanation/chain-of-custody.md)
- [Tools](docs/reference/tools.md) · [CLI reference](docs/reference/cli.md) · [How-to guides](docs/index.md#how-to-guides)
- [Security model](docs/explanation/security-model.md) · [Ethics and law](docs/explanation/ethics-and-law.md) · [Contributing](docs/project/contributing.md)

Reference pages are generated from the code by `tools/build_docs.py`.

## From C.A.T. to AKITA

C.A.T. (Cyberuniverse Analysis Tool) v8.73.0 was a set of Brave extensions: a hub with about 50 modules, a multi-search page and a catalogue of over 200 OSINT services. It worked entirely inside the browser, so it was limited by what an extension may do: no local processes, no command-line tools, no tamper-evident storage and no reproducible evidence handling.

AKITA keeps what worked and replaces the foundations:

| Area | C.A.T. v8.73.0 | AKITA 0.1-alpha.1 |
|---|---|---|
| Platform | Brave (Chromium extensions) | **LibreWolf** (privacy-hardened Firefox, Manifest V3) |
| Engine | JavaScript inside the extension | **Rewritten engine in Python** (standard library only), running locally |
| Browser ↔ engine | none | Native messaging host (stdin/stdout, no open ports) |
| Evidence | browser downloads | **Content-addressed evidence store** (SHA-256, read-only) |
| Activity log | none | **LogVault**: hash-chained, append-only log (SQLite triggers block edits) and RFC 3161 timestamps |
| External tools | links only | **Runner**: allow-listed tools in isolated processes (Windows Job Objects), proxy/Tor routes, results stored as evidence |
| Command line | none | **AKITA CLI** with full feature parity and a full-screen terminal UI |
| Workflow | flat list of modules | **Interface organised around the investigation process** (Berkeley Protocol) |
| Tools | ~50 in-browser modules | **59 tools**: 28 built-in rewrites of C.A.T. modules, 15 open-source tools, scrapers, system tools |

The name changed because the architecture changed: AKITA is a new program that pays tribute to C.A.T. rather than a new version of it.

---

## What is new in 0.1-alpha.1

### Rewritten engine (`engine/`)

- Python 3.11+, standard library only (the optional terminal UI uses Textual).
- Cases, content-addressed evidence (SHA-256, read-only files), Markdown notes compatible with Obsidian, daily journal.
- **LogVault**: every action is recorded in a hash chain; the SQLite schema forbids UPDATE and DELETE. Verification detects any change.
- **RFC 3161 timestamps** of the log head and of individual files (FreeTSA, DigiCert, Sectigo), with OpenSSL signature verification when available.
- **Runner**: executes only allow-listed tools (`engine/akita/tools.json` plus user-defined ones), without a shell, with pattern-validated parameters and time limits. Every run produces a manifest, files stored as evidence and a LogVault entry.
- **Isolation**: each run is placed in a Windows Job Object (default limit 4 GB of memory and 64 processes; closing kills the whole process tree). Peak memory is recorded in the manifest.
- **Network routes per run**: direct, proxy, Tor (SOCKS5 with remote DNS) or offline.
- **Secrets** (API keys, session strings) are stored in Windows Credential Manager, never in files.
- **Pinned external tools**: Git sources pinned to a commit and PyPI packages pinned to a version, each in its own virtual environment, with the installed version verified.

### LibreWolf extension — AKITA HUB (`extension/hub/`)

- Manifest V3, TypeScript (strict), built with esbuild; grayscale interface.
- **Home page: C.A.T. modules** grouped by category, with search and status filter.
- **Top bar: investigation stages 0–7**, left to right, with counters. Each stage shows the tools assigned to it.
- **Left menu**: Board, Notes, LogVault, Tools, Sources (Services, Repositories), System (Browser), Console.
- **Case board**: tasks in To do / In progress / Done columns (drag and drop), tasks linked to tools (run in the background; the task moves to Done when the run finishes), pinned items, methodological warnings, running tools and recent events.
- **Command palette (Ctrl+K)**: paste a lead (e-mail, domain, username, phone, URL, IP, coordinates, tax ID, file hash); AKITA detects its type and suggests tools with pre-filled parameters.
- **PageLab**: page analysis from the context menu — tracking IDs (Google Analytics, GTM, AdSense, Meta Pixel, Yandex Metrica, site verifications) with links to other sites sharing the same ID, contacts, company IDs, social profiles, external domains, forms, frames and JSON-LD.
- **Context menu**: screenshot as evidence, page HTML as evidence, selection to journal, “analyse selection” (detects the lead type and runs the right tool), “trace link”.
- **Map** of results (Leaflet bundled locally, grayscale tiles): radar, traceroute with geolocated hops, nearby objects, Wi-Fi/cell locations, coordinates.
- **Case graph** of relations returned by tools; **case report** (Markdown + HTML).
- **Notes** editor (CodeMirror 6): Markdown highlighting, YAML front matter, `[[wikilinks]]`, search, Ctrl+S.
- **Watches**: any tool can run periodically; new results go to the case log and to a notification.
- **Services** (219 OSINT services from the C.A.T. catalogue) and **Repositories** (425 open-source OSINT repositories).
- **Browser**: tab list with containers, cookies, a dedicated container per case.
- **Console**: engine commands inside the browser (advanced users).

### AKITA CLI and terminal UI

- Everything the HUB does is available in the terminal; a parity test fails if a HUB function lacks a CLI command.
- New commands: `status`, `board`, `task`, `pin`, `plan`, `triage`, `verify`, `suggest`, `graph` (tree, GraphML, DOT, JSON), `report`, `sources`.
- `akita tui`: full-screen grayscale terminal interface (board, suggestions, triage, verification, log, command field on Ctrl+K).
- `--json` output on every command for scripting.

### Investigation process

The interface follows the Berkeley Protocol on Digital Open Source Investigations (UN OHCHR and UC Berkeley, 2022), extended with planning and reporting from the intelligence cycle. See [Investigation process](#investigation-process).

### New and extended tools

- **28 built-in tools** rewritten from C.A.T. modules and extended (traceroute with anycast/CDN detection, AIS ships with flag-of-convenience marking, GLEIF full-text search, the new Polish VAT registry API and others).
- **15 open-source tools** selected from [awesome-osint-repos](https://github.com/osintshifu/awesome-osint-repos): holehe, socialscan, ignorant, user-scanner, linkook, socid-extractor, dnstwist, puncia, waymore, trafilatura, markitdown, gallery-dl, ShadowFinder, OnionSearch, telegram-phone-number-checker. Maigret and Sherlock moved to pinned environments.
- **Scrapers** from the author’s repositories (Nitter, Telegram, systematic literature review), pinned to commits.

---

## Investigation process

AKITA organises work in eight stages. The current stage of a case is computed automatically from what is outstanding.

| # | Stage | Purpose | Main tools and views |
|---|---|---|---|
| 0 | Plan | research questions, scope, legal and ethical limits, hypotheses | Plan, literature review tools |
| 1 | Reconnaissance | searching and monitoring | 30 tools: people, accounts, domains, infrastructure, places, dark web |
| 2 | Triage | decide whether to collect: relevance, proportionality, privacy | triage queue with mandatory justification |
| 3 | Collection | capture pages, files and tool output | PageLab, screenshots, scrapers, archives |
| 4 | Preservation | SHA-256, LogVault, RFC 3161 timestamps | Evidence, LogVault |
| 5 | Verification | source, file and content | verification cards (source A–F, information 1–6), FileLab, LensLab, TimeLab, Gnomon, ShadowFinder |
| 6 | Analysis | relations, patterns, hypotheses, gaps | case graph, map, ChainLab, PatternLab |
| 7 | Report | conclusions linked to evidence | case report with the investigation timeline |

Every action is logged with its stage, and the report contains a section “Investigation process (Berkeley Protocol)”. Details: [stage pages](docs/process/plan.md) and [Methodology](docs/explanation/methodology.md).

---

## Tools

| Group | Tools |
|---|---|
| People and identity | MultiSearch (69 search engines), Permutator, Translit, PhoneScope, MailScope, Stamp (e-mail headers), Bazar (classifieds), Maigret, Sherlock, holehe, socialscan, ignorant, user-scanner, linkook, socid-extractor |
| Websites and domains | DNS, RDAP, crt.sh, HTTP headers, IPScope, Traceroute, LinkScope, TimeLab, SafeCheck, PatternLab, MyIP, dnstwist, puncia, waymore, trafilatura |
| Companies and finance | RegistryPL (Polish VAT registry and KRS), CorpScope (GLEIF, sanctions), ChainLab (BTC, ETH) |
| Geolocation | GeoConvert, GeoQuery (Overpass), Gnomon (sun, shadow, moon), Eter (Wi-Fi and cell towers), Radar (aircraft, earthquakes), AIS (ships), Spectrum, Guardian, RayLab, ShadowFinder |
| Media and files | FileLab (EXIF/GPS, XMP, C2PA, PDF, Office), LensLab, FactLab, VideoLab (yt-dlp), gallery-dl, MarkItDown |
| Social media | Nitter, Telegram (fetch, crawl, network), Telegram phone checker |
| Literature | SLR Open Access, SLR metadata, SLR citation snowballing |
| Dark web | OnionSearch (Tor only) |
| Case | Report |

Full tool documentation: [tool pages](docs/reference/tools.md). Selection of open-source tools: [Repositories](docs/reference/repositories.md).

---

## Installation (Windows)

1. Install Python 3.11+, Node.js 20+ (only needed to build the extension) and LibreWolf:

   ```powershell
   winget install Python.Python.3.13
   winget install OpenJS.NodeJS.LTS
   winget install LibreWolf.LibreWolf
   ```

2. In PowerShell, in the repository folder:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

   The script installs the engine (with the terminal UI), runs the tests, registers the native messaging host and builds `dist\akita-hub-0.1-alpha.1.xpi`.

3. Install the extension in LibreWolf:
   - permanently: `about:config` → `xpinstall.signatures.required = false`, then `about:addons` → gear icon → “Install Add-on From File…” → the XPI file;
   - for testing: `about:debugging` → “Load Temporary Add-on…” → `extension\hub\build\manifest.json`.

4. Click the AKITA icon on the toolbar.

Optional tools are installed on demand: `akita tool install holehe` (or the Install button in the HUB).

Uninstall: `.\install.ps1 -Uninstall` (case data is kept).

---

## Quick start

```powershell
akita case new "Example investigation"
akita plan set --question "Who operates example.com?" --scope "example.com and related infrastructure" --limits "public sources only"
akita suggest example.com            # detect the lead type and list tools
akita suggest example.com --run 1    # run the first suggestion as a task
akita status                         # board in the terminal
akita triage add https://example.com/contact --label "Contact page"
akita evidence add screenshot.png --source https://example.com
akita verify set 3f2a9c1b --source B --info 2 --verdict verified
akita report
akita tui                            # full-screen terminal interface
```

In the HUB the same flow is: Board → Ctrl+K → paste a lead → Run; then Triage, Verification and Report in the top bar.

---

## CLI reference

```text
akita case new "title" | use <slug> | list | show
akita evidence add <file> [--source URL] | list | verify
akita log list [-n N] [--all] | verify | export
akita note add "text" | new "title" [--body ...] | list | show <file> | edit <file>
akita tool list | info | install | run | start | jobs | status | cancel | result | login
akita stamp log | file <path|sha256> | list | verify
akita secret set <group> <NAME> | list | delete
akita host install | uninstall | status
akita status | board | tui
akita plan show | set --question ... --scope ... --limits ... | hypothesis "..." | status <id> <state>
akita task add "title" [--stage N] [--tool X -p k=v] | list | move <id> <column> | stage <id> <stage> | done <id> | run <id> | rm <id>
akita triage add <url> | list | collect <id> "reason" | reject <id> "reason"
akita verify list | set <sha> --source A-F --info 1-6 [--verdict verified|rejected|in progress]
akita pin add <kind> "label" [--ref ...] | list | rm <id>
akita suggest <lead> [--run N] [--task]
akita graph [--format tree|graphml|dot|json] [-o file]
akita report
akita sources [query] [--repos]
akita shell                       # interactive console (advanced)
akita --json <command>            # machine-readable output
```

---

## Data, security and chain of custody

- Data folder: `%LOCALAPPDATA%\AKITA` (override with `AKITA_HOME`); notes in `notes\<case>` (override with `AKITA_NOTES`).
- Evidence files are stored by SHA-256 and made read-only; `akita evidence verify` recomputes all hashes.
- LogVault entries contain the hash of the previous entry; `akita log verify` checks the whole chain.
- RFC 3161 timestamps prove that the log or a file existed in a given state at a given time.
- The native messaging host only accepts the AKITA extension and opens no network ports.
- Tools run without a shell, with validated parameters, in Windows Job Objects, on a route you choose (direct, proxy, Tor, offline).
- Secrets live in Windows Credential Manager.
- Triage requires a written justification, supporting data minimisation and privacy as recommended by the Berkeley Protocol.

---

## Repository layout

```text
engine/      Python engine: core, CLI, terminal UI, native host, Runner, built-in tools (akita/t), tests
extension/   LibreWolf extension AKITA HUB: src/*.ts, static/ (HTML, CSS, manifest, catalogues), build/
tools/       build and test scripts: build_xpi.py, gen_catalog.py, gen_repos.py, LibreWolf tests (Marionette)
docs/        documentation: process, tools, open-source selection, architecture decisions (adr/)
plans/       roadmap and milestones
assets/      graphics
```

---

## Tests

```powershell
cd engine; python -W ignore -m unittest discover -s tests   # engine: 68 tests
cd extension\hub; npm test                                   # PageLab in jsdom
python tools\e2e_tools.py                                    # all tools through the Runner (needs network)
python tools\test_process_librewolf.py                       # HUB in a real LibreWolf (temporary profile)
python tools\test_hub_librewolf.py                           # Notes editor in LibreWolf
```

---

## Credits and licences

- AKITA builds on **C.A.T. — Cyberuniverse Analysis Tool v8.73.0**, its module catalogue and its list of OSINT services. AKITA is its successor and pays tribute to it.
- The investigation model follows the **Berkeley Protocol on Digital Open Source Investigations** (UN OHCHR and UC Berkeley Human Rights Center, 2022).
- Open-source tools were selected from **awesome-osint-repos** by osintshifu (MIT); each integrated tool keeps its own licence (MIT, GPL, Apache-2.0, MPL-2.0), listed in [`docs/project/licenses.md`](docs/project/licenses.md).
- Bundled libraries: Leaflet (BSD-2-Clause), CodeMirror 6 (MIT), Textual (MIT, optional).
- Map tiles: © OpenStreetMap contributors, © CARTO.

AKITA is released under the **GNU General Public License v3.0**. See [`LICENSE`](LICENSE).
