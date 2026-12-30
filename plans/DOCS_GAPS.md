# Documentation — status and remaining gaps

Status 2026-12-30. Companion to [DOCUMENTATION_PLAN.md](DOCUMENTATION_PLAN.md).

## Stages

| stage | status |
|---|---|
| D0 Inventory | done: glossary, this list |
| D1 Skeleton and tooling | done: `tools/build_docs.py` (reference, stage tool tables, changelog, licences, index, TOC, link check, `--external`) |
| D2 Documentation in the HUB | done: `#docs` tab, tree, search, "?" on stages and tools, Ctrl+K "Docs", `akita docs`, TUI F1, docs packaged with the engine |
| D3 Getting started | done: 4 pages, `test` examples executed by `test_docs_examples.py`, screenshots from LibreWolf |
| D4 Process | done: 8 stage pages, methodology, chain of custody; `PROCESS.md` removed |
| D5 Tools | done: manual blocks of all 59 tool pages; `TOOLS.md` removed |
| D6 How-to guides | done: 11 guides |
| D7 Explanation | done: architecture, security model, ethics and law, from C.A.T. to AKITA; root `SECURITY.md` |
| D8 Project | done: changelog (generated), roadmap, contributing, style guide, licences (generated list), FAQ, troubleshooting |
| D9 Review and release | automated checks done; subject-matter review by the owner pending |

## Remaining gaps (code, not documentation)

- Many CLI arguments have no `help=` text; the generated CLI reference shows empty cells.
- Watches have no CLI counterpart; they live in the browser profile.
- `myip` is not assigned to any stage in `process.ts`.
- Polish strings remain in `build_xpi.py`, `build.mjs` comments and some error messages.
- C.A.T. source files named in open decision 4 (`ETYKA_I_PRAWO.md`, `SECURITY.md`, `CONTRIBUTING.md`, `THIRD_PARTY_NOTICES.md`) are not in the C.A.T. 8.73.0 copy on disk; the AKITA pages were written from the code and primary sources instead.
- External link check: some catalogue services fail TLS verification (minkarta.lantmateriet.se, geoportal.sk); review the catalogue entries.

## For the subject-matter review

- Berkeley Protocol references (chapters, sections, pages) in `process/*` and `explanation/methodology.md`.
- GDPR table in `explanation/ethics-and-law.md`.
- Tool pages: interpretation and pitfalls against the working tools.
