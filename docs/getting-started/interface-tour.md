# Interface tour

The HUB is a tab in LibreWolf. It talks to the local engine through native messaging; nothing is sent to a server.

## What you will learn

Where things are in the HUB and which CLI command matches each part.

## Before you start

The extension is loaded and the engine is registered ([Install on Windows](install.md)).

## Steps

### Home page

Opens first; clicking the AKITA logo returns to it. It shows the C.A.T. modules grouped by category (search and people, pages and infrastructure, companies and registries, geolocation, files and verification, documentation and report). Each module opens its AKITA counterpart. See the [module map](../reference/modules.md).

![Home page with C.A.T. modules](../img/ui/00_modules.png)

### Top bar: stages

Eight stages from 0 Plan to 7 Report, each with a counter of outstanding work. The current stage of the case is marked. A click opens the stage: its form (plan, triage, verification cards, graph, report) and, at the top, the stage tools in the suggested order of use. Every stage has its own [process page](../process/plan.md).

![Stage 0 Plan](../img/ui/02_plan.png)

### Left menu

| item | content | CLI |
|---|---|---|
| Board | stage bar, warnings, tasks in To do / In progress / Established, pins, running tools, recent LogVault events | `akita status`, `akita board` |
| Notebook | Markdown notes and the daily journal (CodeMirror editor) | `akita note` |
| LogVault | case log, chain check, RFC 3161 timestamps | `akita log`, `akita stamp` |
| Tools | all Runner tools with forms, install buttons and job results | `akita tool` |
| Sources | Services (external OSINT services) and Repositories | `akita sources` |
| System | browser-related settings and status | — |
| Console | the `akita` CLI inside the HUB (without `shell` and `host`) | — |

![Board](../img/ui/01_board.png)

### Ctrl+K palette

Paste any lead: e-mail, domain, login, phone, URL, IP, coordinates, Polish NIP, file hash. AKITA detects the type and suggests tools with ready parameters. From the result you can run the tool, add it as a task, send the lead to triage, pin it or write it to the journal. CLI: `akita suggest <lead>`.

![Ctrl+K palette](../img/ui/07_palette.png)

### Context menu on web pages

| item | effect |
|---|---|
| AKITA: screenshot of the view as evidence | PNG of the visible area, added as evidence with the page URL |
| AKITA: save page HTML as evidence | page HTML as evidence |
| AKITA: PageLab — analyse page | content, links, metadata of the tab |
| AKITA: selection to journal | selected text into today's journal |
| AKITA: analyse selection | the selection as a Ctrl+K lead |
| AKITA: trace link (LinkScope) | redirect chain of a link |
| AKITA: open HUB | opens the HUB tab |

## What you have now

A map of the HUB. The same functions exist in the CLI; the `ParityTest` test keeps them in step.

## Next steps

- [CLI quickstart](cli-quickstart.md)
- [Your first case](first-case.md)
