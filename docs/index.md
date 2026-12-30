# AKITA documentation

AKITA — Advanced Kit for Intelligence & Threat Analysis — is a local toolkit for open-source investigations. It has one Python engine and two interfaces: the HUB extension in LibreWolf and the `akita` command line (with `akita shell` and `akita tui`). The successor of C.A.T. 8.73.0.

This documentation follows the [Diátaxis](https://diataxis.fr/) structure: tutorials, how-to guides, reference and explanation are kept apart.

## Getting started

- [Install on Windows](getting-started/install.md)
- [Your first case](getting-started/first-case.md) — from plan to report on `example.com`
- [Interface tour](getting-started/interface-tour.md)
- [CLI quickstart](getting-started/cli-quickstart.md)

## Process

An investigation moves through eight stages based on the Berkeley Protocol and the intelligence cycle. See [Methodology](explanation/methodology.md).

| no. | stage | page |
|---|---|---|
| 0 | Plan | [plan](process/plan.md) |
| 1 | Reconnaissance | [recon](process/recon.md) |
| 2 | Triage | [triage](process/triage.md) |
| 3 | Collection | [collection](process/collection.md) |
| 4 | Preservation | [preservation](process/preservation.md) |
| 5 | Verification | [verification](process/verification.md) |
| 6 | Analysis | [analysis](process/analysis.md) |
| 7 | Report | [report](process/report.md) |

## How-to guides

[Verify a photo](how-to/verify-a-photo.md) · [Investigate a domain](how-to/investigate-a-domain.md) · [Profile an account](how-to/profile-an-account.md) · [Telegram research](how-to/telegram-research.md) · [Literature review](how-to/literature-review.md) · [Watch a source](how-to/watch-a-source.md) · [Timestamp evidence](how-to/timestamp-evidence.md) · [Tor or proxy](how-to/use-tor-or-proxy.md) · [Custom tool](how-to/add-a-custom-tool.md) · [Export and share](how-to/export-and-share.md) · [Migrate old data](how-to/migrate-old-data.md)

## Reference

Generated from the code by `tools/build_docs.py`:
[Tools](reference/tools.md) · [CLI](reference/cli.md) · [RPC protocol](reference/rpc.md) · [External services](reference/services.md) · [Module map](reference/modules.md) · [Repositories](reference/repositories.md)

Hand-written: [Data formats](reference/data-formats.md) · [Data folders](reference/data-folders.md) · [Settings](reference/settings.md) · [Glossary](reference/glossary.md)

## Explanation

[Methodology](explanation/methodology.md) · [Chain of custody](explanation/chain-of-custody.md) · [Architecture](explanation/architecture.md) · [Security model](explanation/security-model.md) · [Ethics and law](explanation/ethics-and-law.md) · [From C.A.T. to AKITA](explanation/from-cat-to-akita.md) · [Design decisions](explanation/design-decisions.md)

## Project

[Changelog](project/changelog.md) · [Roadmap](project/roadmap.md) · [Contributing](project/contributing.md) · [Style guide](project/style-guide.md) · [Licences](project/licenses.md) · [FAQ](project/faq.md) · [Troubleshooting](project/troubleshooting.md)

In the HUB this documentation is the **Documentation** item in the left menu; in the terminal: `akita docs`, `akita docs <topic>`, `akita docs search <phrase>`; in `akita tui`: F1.
