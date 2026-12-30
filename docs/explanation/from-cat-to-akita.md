# From C.A.T. to AKITA

AKITA is the successor of C.A.T. (Cyberuniverse Analysis Tool) 8.73.0. This page records what was carried over, what changed and why.

## Summary

C.A.T. was a set of about fifty browser modules, each a separate extension with its own logic and storage. AKITA keeps the module catalogue and the service catalogue, and moves the logic into one local engine with one evidence register, one log and one investigation process. C.A.T. stays a separate, frozen reference project (ADR-001).

## Discussion

### What was carried over

- **The module catalogue.** All 50 C.A.T. modules are listed on the HUB home page with their AKITA counterpart; see the [module map](../reference/modules.md). Status in 0.1-alpha.1: 36 ready, 8 partial, 3 planned, 3 outside AKITA.
- **The service catalogue.** The links to external OSINT services ([External services](../reference/services.md)).
- **The analytical modules**, rewritten as built-in engine tools with the same names: MultiSearch, Permutator, Translit, PhoneScope, MailScope, Stamp, LinkScope, TimeLab, SafeCheck, PatternLab, IPScope, RegistryPL, CorpScope, ChainLab, GeoConvert, GeoQuery, Gnomon, Eter, Radar, Spectrum, RayLab, FileLab, LensLab and others.
- **The gfxmz collectors** (Nitter, Telegram, SLR scripts), now as pinned Runner tools.

### What changed, and why

| C.A.T. | AKITA | reason |
|---|---|---|
| ~50 extensions, each a trust boundary | one HUB extension, page access only on request | fewer permissions, one place to audit (ADR-004) |
| logic in each extension (JavaScript) | one Python engine, two interfaces (HUB and CLI) | one logic, one evidence register, access to the Python OSINT ecosystem (ADR-003) |
| results kept per module | SHA-256 evidence store and LogVault hash chain, RFC 3161 timestamps | chain of custody for all results (ADR-008) |
| modules side by side | eight stages of the Berkeley Protocol and the intelligence cycle, Board | method made visible ([Methodology](methodology.md)) |
| Brave and LibreWolf | LibreWolf only | containers, stable ids, background page with DOM; half the testing cost (ADR-002) |
| JavaScript | TypeScript in strict mode, esbuild without a framework | type safety, reproducible builds (ADR-005, ADR-006) |
| Polish interface | English interface, data and documentation; Polish data migrated automatically | international review and use (ADR-012) |
| helper programs per module (VideoLab, Personas, Meridian) | Runner tools in their own venvs, Job Object isolation | one installation and isolation model |

### Outside AKITA

- **Bastion** (ad blocking): provided by uBlock Origin built into LibreWolf; autoconsent stays (ADR-011).
- **Grimoire** (removing page elements): uBlock Origin's element picker.
- **Deinstaller**: not needed; LibreWolf has `about:addons`.
- **Android apps** (for example Spectrum for Android): a separate repository, connected through a versioned data exchange schema (ADR-011).

### Rewritten because of LibreWolf

LibreWolf (Gecko) lacks some Chromium extension APIs (`debugger`, `offscreen`, `pageCapture`, `favicon`). PageCapture, TimeLab and TabLab were rewritten; Personas are based on Firefox containers (ADR-002).

### Thanks

C.A.T. was built over many versions. Its catalogues and module ideas are the base of AKITA, and the C.A.T. code remains available as a reference.

## Primary sources

- [Design decisions (ADR)](design-decisions.md)
- [Module map](../reference/modules.md), generated from `extension/hub/static/catalog.json` (source: C.A.T. 8.73.0 `module-catalog.js`)
