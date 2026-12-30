# Roadmap

Milestones of AKITA. The detailed history of the development builds is in the master plan (`plans/README.md`) and in the [changelog](changelog.md).

## Milestones

| milestone | scope | status |
|---|---|---|
| KM1 | Engine core (cases, evidence store, LogVault, notes, CLI), native messaging host, HUB skeleton, Runner, installer and CI | done |
| KM2 | HUB in TypeScript, Job Object and routes, IPScope in the engine, RFC 3161 | done |
| KM3 | 28 built-in tools (people, web, companies, geo, media, report), relation graph, case report | done |
| KM4 | Map, watches, PageLab, AIS, Notebook on CodeMirror 6; investigation process (Board, stages, triage, verification), CLI parity, TUI | done |
| KM5 | Content: note on the C.A.T. origin, user documentation, GitHub repository, English translation | in progress |
| KM6 | Analysis layer: HypoLab (analysis of competing hypotheses), IncidentLab (DISARM/STIX), report templates, playbooks; Meridian (GeoCLIP), Fonoskop (audio) | planned |
| KM7 | Linux, then macOS; hard network blocking for the `none` route; release 1.0 | planned |

## Documentation

| item | status |
|---|---|
| D0–D3: inventory, generators, Documentation tab, `akita docs`, getting started | done in 0.1-alpha.1 |
| D4–D8: process, tool pages, how-to guides, explanation, project pages | done in 0.1-alpha.1 |
| D9: subject-matter review and release | in progress |
| Documentation website (GitHub Pages) from the same `docs/` | later |
| Polish translation (`docs/pl/`) | later, with KM7 i18n |

## Known gaps

- Watches have no CLI counterpart and live in the browser profile.
- Job Object isolation and the Credential Manager are Windows-only.
- The `none` route is not a firewall.
- Timestamps from DigiCert and Sectigo are verified without the TSA signature (CA certificates not configured).
