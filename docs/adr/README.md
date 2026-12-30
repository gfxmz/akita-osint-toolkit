# Architecture decision records (ADR)

Format: context, decision, consequences, rejected options. Status: accepted 2026-12-29.

## ADR-001 Name and continuity

AKITA — Advanced Kit for Intelligence & Threat Analysis — is the successor of C.A.T. (Cyberuniverse Analysis Tool) v8.73.0. C.A.T. remains a separate, frozen reference project (outside the AKITA repository); the module catalog (`tools/data/`) and the services catalog (`extension/hub/static/external.json`) were carried over from C.A.T. The AKITA documentation contains a note on the C.A.T. origin and the reasons for the changes.

## ADR-002 One browser: LibreWolf

AKITA runs only in LibreWolf (Gecko, MV3). This makes containers, stable IDs (`gecko.id`) and a background page with DOM available without compromises. Consequence: no `debugger`, `offscreen`, `pageCapture` or `favicon`, so PageCapture, TimeLab and TabLab had to be rewritten and Personas based on containers. Rejected: a shared Brave and LibreWolf build, because it doubles the testing cost.

## ADR-003 One engine, two interfaces

A local Python engine stores cases, evidence, LogVault, notes and the Runner. The interfaces are the LibreWolf extension and the `akita` CLI. API-based modules move their logic into the engine. Reasoning: one logic, one evidence register, access to the Python OSINT ecosystem. Rejected: a separate terminal program (duplicated logic) and Go or Rust (cut off from Python tools).

## ADR-004 Extension grouping

Originally planned: 7 extensions by domain and permission scope (Core, Network, Identity, Media, GEOINT, Entities, Web page), with Personas separate, so that the Core with the evidence register has no access to web pages. Rejected: 45 separate extensions (45 trust boundaries, 45 background pages). In 0.1-alpha.1 a single HUB extension ships; web page access is requested at runtime (optional permissions) only for PageLab and cookies.

## ADR-005 TypeScript in stages

New code is written in TypeScript in `strict` mode. Old JS first gets `checkJs` and moves to `.ts` at the first significant change. Messages between components are validated at run time against a schema. Rejected: rewriting everything at once, because without tests the regression risk is too high.

## ADR-006 Build without a framework

A custom esbuild script, locked dependency versions, SBOM (CycloneDX), reproducible XPIs. Rejected: WXT, because it brings a large dependency chain.

## ADR-007 No external dependencies in the engine core

The engine core uses only the Python standard library (sqlite3, hashlib, json, argparse). Dependencies are allowed only in plugins and Runner tools, each in its own venv (the optional TUI uses Textual). Reasoning: supply chain and auditability.

## ADR-008 Evidence and register

Evidence lives in an append-only store addressed by SHA-256. LogVault is a table with a hash chain (every entry contains the hash of the previous one), verified with `akita log verify`. RFC 3161 timestamps anchor the chain head in time.

## ADR-009 Notebook on Markdown files

Notes are `.md` files with YAML frontmatter in an Obsidian-compatible folder. The engine writes only inside the notes folder, and the hash of every saved version goes to LogVault.

## ADR-010 Platform order

Windows first, because that is where the owner tests immediately. Linux next, macOS last.

## ADR-011 Bastion and Android

Ad blocking is taken over by uBlock Origin built into LibreWolf; autoconsent remains from Bastion. Android apps move to a separate repository, connected to AKITA through a versioned data exchange schema.

## ADR-012 English as the project language

From 0.1-alpha.1 the code, user interface, data catalogs and documentation are in English, so the toolkit can be reviewed and used internationally. Identifiers (stage ids, data folders, result keys) were renamed; legacy Polish keys are still read and migrated automatically, so data from the development builds is not lost.
