# AKITA 0.1-alpha.1 — Documentation plan

Documentation is part of the product, not an add-on to the repository. **Documentation** becomes a main item in the HUB's left menu (directly below Board) and works offline. The same content appears on GitHub, in the CLI and in the TUI. Language: English, like the rest of the project.

## 1. Principles

1. **Single source.** All texts live in `docs/` as Markdown files. The HUB, GitHub, the CLI and the TUI read the same files; there are no hand-maintained copies.
2. **Generate wherever possible.** Tool, parameter, CLI command, RPC method, stage and service descriptions are generated from `tools.json`, `cli.py`/`cli_process.py`, `host.py`, `board.py`, `external.json`, `catalog.json` and `repos.json`, so the documentation cannot drift from the code.
3. **Diátaxis structure.** Four kinds of text that do not mix:
   - tutorials (Getting started): learning by doing;
   - how-to guides: a specific task step by step;
   - reference: dry facts generated from the code;
   - explanation: methodology, architecture, reasoning.
4. **Context help.** Every stage, tool and form in the HUB has a "?" button that opens the matching documentation page. In the CLI, `akita docs <topic>` does the same.
5. **Verifiability.** Every statement about an external source, law or method links to the primary source (Berkeley Protocol, RFC 3161, licences, API terms).
6. **Greyscale visuals.** Screenshots and diagrams are produced automatically by the LibreWolf tests, in the HUB palette.

## 2. Documentation structure

```
docs/
  index.md                       Documentation home (content map, search)
  getting-started/
    install.md                   Windows install: Python, Node, LibreWolf, install.ps1, host
    first-case.md                first case from plan to report (tutorial on example.com)
    interface-tour.md            HUB tour: stage bar, left menu, Ctrl+K palette
    cli-quickstart.md            the same in the terminal: akita, akita shell, akita tui
  process/                       investigation stages (one page per stage 0–7)
    plan.md  recon.md  triage.md  collection.md  preservation.md  verification.md  analysis.md  report.md
  how-to/
    verify-a-photo.md            photo geolocation and time (FileLab, Gnomon, RayLab, LensLab)
    investigate-a-domain.md      IPScope, RDAP, crt.sh, SafeCheck, TimeLab, traceroute
    profile-an-account.md        login and e-mail (Maigret, Sherlock, holehe, Permutator), with ethical limits
    telegram-research.md         telegram-fetch / crawl / network, secrets and session
    literature-review.md         slr-oa, slr-metadata, slr-snowball
    watch-a-source.md            background watches and notifications
    timestamp-evidence.md        RFC 3161: timestamping and verification
    use-tor-or-proxy.md          routes direct / proxy / tor / none
    add-a-custom-tool.md         user_tools.json, parameter kinds, security
    export-and-share.md          MD/HTML report, LogVault export, GraphML for Gephi
    migrate-old-data.md          moving data from the 9.0.0 development builds
  reference/                     generated
    tools/<id>.md                one page for each of the 59 tools
    cli.md                       all commands and options (from argparse)
    rpc.md                       native messaging protocol (methods, parameters, results)
    data-formats.md              result.json, report.json, _manifest.json, akita-board/1, LogVault
    data-folders.md              AKITA_HOME: runs, board, notes, evidence, tools, settings.json
    settings.md                  settings.json, environment variables, secrets
    services.md                  219 external services (from external.json)
    modules.md                   C.A.T. → AKITA module map (from catalog.json)
    repositories.md              425 open-source repositories (from repos.json)
    glossary.md                  glossary: lead, triage, pin, run, evidence, hash chain, TSA…
  explanation/
    methodology.md               Berkeley Protocol, intelligence cycle, Admiralty scale A–F / 1–6
    chain-of-custody.md          SHA-256, LogVault, timestamps, what is and is not evidence
    architecture.md              engine + HUB + CLI, native messaging, Runner, Job Object (diagrams)
    security-model.md            threat model, extension permissions, secrets, isolation, no telemetry
    ethics-and-law.md            legality, GDPR, data minimisation, service terms, limits
    from-cat-to-akita.md         tribute to C.A.T., what was carried over, what changed and why
    design-decisions.md          ADRs (currently docs/adr/README.md)
  project/
    changelog.md  roadmap.md  contributing.md  style-guide.md  licenses.md  faq.md  troubleshooting.md
```

The existing files move to their places:

- `PROCESS.md` splits into `process/*` and `explanation/methodology.md`;
- `TOOLS.md` splits into `reference/tools/*` and the how-to guides;
- `AWESOME_OSINT.md` becomes `reference/repositories.md`;
- `adr/README.md` becomes `explanation/design-decisions.md`.

## 3. Page templates

**Tool page** (generated, with room for hand-written content):

1. Name, group, stages where it appears, the C.A.T. module it comes from.
2. What it is for and what it is not for (limits of reliability).
3. Parameters: name, kind, required, default, pattern (from `tools.json`).
4. Routes, required secrets, installation, isolation limits.
5. Data sources with links and licences; behaviour when a source fails.
6. Output: files, columns, graph relations, summary cards.
7. Example in the HUB (screenshot) and in the CLI (command with output).
8. Interpretation and common pitfalls, e.g. IP geolocation, anycast, false username matches.
9. Ethical and legal notes.

**Stage page:** the purpose according to the Protocol, actions in AKITA (HUB and CLI), stage tools, what goes to LogVault, methodological warnings, an example from the tutorial.

**How-to guide:** when to use it, prerequisites, steps, expected result, what to do when something fails.

## 4. Documentation in the HUB

- **Left menu:** a new "Documentation" item below Board, opening the `#docs` tab.
- **Tab layout:** table of contents on the left (section tree), content in the middle, page headings on the right, breadcrumb at the top.
- **Search:** full-text and offline, using a `docs-index.json` index built at build time.
- **Links:**
  - links between pages work inside the HUB (`#docs/how-to/verify-a-photo`);
  - "Open tool" links on tool pages open the tool form;
  - "Go to stage" links open the stage.
- **Context help:** a "?" button next to every stage, tool and form field; the Ctrl+K palette also searches the documentation.
- **Rendering:** the existing safe `md.ts` renderer (no innerHTML), extended with tables, heading anchors and callout blocks.
- **Build:** a `tools/build_docs.py` script:
  1. generates the reference pages;
  2. copies `docs/` to `extension/hub/static/docs/`;
  3. builds the index and table of contents;
  4. checks links.

  `npm run build` and `build_xpi.py` call it.
- **Version:** every page footer shows the AKITA version and the generation date.

## 5. Documentation in the CLI and TUI

- `akita docs` shows the table of contents.
- `akita docs <topic>` prints a page in the terminal (Markdown as plain text).
- `akita docs search <phrase>` searches the documentation.
- `akita tool info <id>` links to the tool's page.
- In the TUI, F1 opens help for the current tab.
- The parity test (`ParityTest`) is extended: every HUB method and every tool must have a documentation page.

## 6. Work stages

| no. | stage | scope | output |
|---|---|---|---|
| D0 | Inventory | review of code, existing documents and gaps; list of undocumented features; glossary | `glossary.md`, gap list |
| D1 | Skeleton and tooling | `docs/` structure, templates, `build_docs.py`, reference generators, link checker | generated `reference/` |
| D2 | Documentation in the HUB | `#docs` tab, tree, search, "?" context help, Ctrl+K; `akita docs` in the CLI | working tab in LibreWolf |
| D3 | Getting started | install, first case, interface tour, CLI quickstart, with automatic screenshots | tutorial executed in a test |
| D4 | Process | 8 stage pages; methodology, chain of custody | `process/`, `explanation/methodology.md` |
| D5 | Tools | hand-written content for 59 tool pages: interpretation, pitfalls, ethics; HUB and CLI examples | `reference/tools/` |
| D6 | How-to guides | the 11 guides from section 2 | `how-to/` |
| D7 | Explanation | architecture with diagrams, security model, ethics and law, from C.A.T. to AKITA | `explanation/` |
| D8 | Project | contributing, style guide, licences (dependency and licence list), FAQ, troubleshooting | `project/` |
| D9 | Review and release | subject-matter review, link and example checks, LibreWolf test, README update | documentation in the 0.1-alpha.1 release |

The order matters: D1–D2 provide the infrastructure, so every later page appears in the HUB immediately and is covered by the tests.

### 6.1 Stage D2 in detail: Documentation tab and `akita docs`

Input from D1: `extension/hub/static/docs/` with the Markdown pages, `docs-toc.json` (section tree, version, generation date) and `docs-index.json` (path, title, headings, plain text).

**HUB (`extension/hub/src/`)**

1. `docs.ts` (new module):
   - loads `docs/docs-toc.json` and `docs/docs-index.json` with `fetch` from the extension package (offline, no host call);
   - router for `#docs` and `#docs/<path>[#anchor]`, with `index` as the default page;
   - three-column layout: section tree (collapsible, current page highlighted), content, page headings ("On this page"); breadcrumb at the top;
   - rewrites relative `.md` links to `#docs/...`; external links open in a new tab with `rel="noopener noreferrer"`;
   - special links: `akita:tool/<id>` opens the tool form, `akita:stage/<id>` opens the stage;
   - footer: AKITA version and generation date from `docs-toc.json`.
2. `md.ts` extensions (still DOM-only, no `innerHTML`):
   - GFM tables;
   - heading anchors with the same slug rule as `build_docs.py`;
   - callout blocks (`> **Note:**`, `> **Warning:**`, `> **Status:**`);
   - fenced code blocks with a copy button.
3. Search: a field above the tree; ranking title > headings > text; results show the title and a fragment with the hit highlighted; keyboard navigation.
4. Left menu: "Documentation" item directly below Board (`hub.html`, `hub.ts`).
5. Context help:
   - a "?" button in every stage header (→ `process/<stage>`) and every tool form (→ `reference/tools/<id>`);
   - the field labels in tool forms link to the parameter table anchor;
   - one helper `helpButton(path)` in `dom.ts`.
6. Ctrl+K palette: documentation pages as a separate result group ("Docs"), using the same index.
7. Styling in `hub.css`: greyscale palette, readable line length (max. ~80 characters), print stylesheet.

**CLI and TUI (`engine/akita/`)**

1. `docs.py` (new, standard library only): finds the docs folder (repository `docs/`, then the installed copy), reads the Markdown, renders it as plain terminal text (headings underlined, tables aligned, links as `text <target>`, code blocks indented).
2. Commands in `cli.py`:
   - `akita docs`: table of contents;
   - `akita docs <topic>`: page by path (`how-to/verify-a-photo`), by tool id (`dns`), by stage (`triage` or `2`) or by unique title fragment; pager when stdout is a terminal;
   - `akita docs search <phrase> [-n 10]`: ranked results with path and fragment;
   - `--json` returns the raw page or the results;
   - `akita docs path`: prints the docs folder location.
3. `akita tool info <id>` ends with `docs: akita docs <id>`.
4. RPC: none needed; the HUB reads the files from the extension package. `cli.exec` allows `docs` (output to the HUB console).
5. TUI: F1 opens the page for the current tab in a scrollable panel; `/` searches.
6. Packaging: `pyproject.toml` includes the docs as package data (`akita/docs/`), copied by `build_docs.py`, so `akita docs` works after `pip install` without the repository.

**Tests (definition of done for D2)**

- `engine/tests/test_docs_cli.py`: table of contents, page by path, tool id and stage number, search ranking, `--json`, unknown topic exits with code 1 and suggestions.
- `extension/hub/test/docs.test.cjs` (jsdom): tree built from `docs-toc.json`, link rewriting, tables and anchors in `md.ts`, no `innerHTML` in the rendered output, search results.
- Parity test: every stage and every tool in the HUB has a working "?" target; every `akita docs` topic resolves in the HUB too.
- `tools/test_process_librewolf.py`: opens `#docs`, searches for "LogVault", clicks a result, uses "?" on a tool form; saves `dist/ui/08_docs.png`.
- Size check: the documentation adds at most ~1.5 MB to the XPI.

**Order of work:** `md.ts` extensions → `docs.ts` and the menu item → search → "?" buttons and Ctrl+K → `docs.py` and `akita docs` → TUI F1 → tests and screenshots.

## 7. Quality control

- **Automated tests** (in CI and in `install.ps1`):
  - every tool in `tools.json`, every CLI command and every RPC method has a page;
  - no dead internal links;
  - external links are checked by a separate job, because it needs the network;
  - CLI examples in code blocks marked `test` are executed in a test case;
  - the `#docs` tab in LibreWolf: tree, search, "?" button, screenshots.
- **Style:** technical English, short sentences, imperative mood in guides, the same names as in the interface (Board, Triage, Established…), ISO dates, SI units.
- **Subject-matter review:** methodology and ethics checked against primary sources; every tool page checked against the working tool.
- **Definition of done for a page:** template filled, example works, screenshot current, links valid, page visible in the HUB, the CLI and on GitHub.

## 8. Maintenance

- A code change without a documentation change fails the tests (generators and coverage test).
- `CHANGELOG.md` gets a "Documentation" section in every release.
- Documentation is versioned with the code; the HUB always shows the version matching the installed engine.
- Screenshots are refreshed by `tools/test_process_librewolf.py` at every release.

## 9. Open decisions (proposed defaults)

1. **Documentation website (GitHub Pages).** Proposed: add it later, built from the same `docs/`. GitHub and the HUB are enough to start.
2. **Polish translation of the documentation.** Proposed: not in 0.1-alpha.1. The structure allows adding `docs/pl/` later (KM7, i18n).
3. **Licence for documentation content.** Proposed: CC BY-SA 4.0 for the texts, separate from the GPL-3.0 code; to be recorded in `licenses.md`.
4. **Ethics and law, security, contributing, third-party notices.** The original C.A.T. folder contains `ETYKA_I_PRAWO.md`, `SECURITY.md`, `CONTRIBUTING.md` and `THIRD_PARTY_NOTICES.md` (in Polish). Proposed: use them as source material, translate and update them for AKITA as `explanation/ethics-and-law.md`, `explanation/security-model.md` (plus a root `SECURITY.md`), `project/contributing.md` and `project/licenses.md`.
