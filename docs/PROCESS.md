# The investigation process in AKITA

Since version 0.1-alpha.1 the AKITA interface (the HUB in LibreWolf, the CLI and the full-screen terminal mode) follows the course of an open-source investigation. Tools no longer sit in equal, unrelated tabs. Instead there is a case Board and eight stages, and the tools and source catalogs support those stages.

## Methodological basis

The framework is the Berkeley Protocol on Digital Open Source Investigations, published in 2022 by the UN Office of the High Commissioner for Human Rights and the Human Rights Center at the University of California, Berkeley: <https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf>.

The Protocol describes six investigation phases: online inquiry, preliminary assessment, collection, preservation, verification and investigative analysis. The phases form a cycle that is repeated many times, because new information opens new leads. Every phase must be documented.

From the classic intelligence cycle (<https://www.intelligence.gov/how-the-ic-works>) AKITA adds a planning stage at the start and a report at the end.

Source and information reliability is graded with the Admiralty scale (A–F for the source, 1–6 for the information), the standard in intelligence analysis.

## Stages

| no. | stage | purpose | in the HUB | in the CLI |
|---|---|---|---|---|
| 0 | Plan | research questions, scope, legal and ethical limits, hypotheses | Plan | `akita plan set / hypothesis / status` |
| 1 | Reconnaissance | search and monitoring | Reconnaissance, Tools, Sources | `akita suggest`, `akita tool`, `akita sources` |
| 2 | Triage | whether to collect: relevance, proportionality, privacy | Triage | `akita triage add / collect / reject` |
| 3 | Collection | screenshots, HTML, PageLab, tool results | Collection (PageLab), context menu | `akita task run`, `akita tool start` |
| 4 | Preservation | SHA-256, LogVault, RFC 3161 timestamps | Preservation, LogVault | `akita evidence`, `akita log`, `akita stamp` |
| 5 | Verification | source, file, content | Verification (cards) | `akita verify set / list` |
| 6 | Analysis | graph, map, hypotheses, gaps | Analysis (graph), Notebook | `akita graph`, `akita note` |
| 7 | Report | conclusions with references to evidence | Report | `akita report` |

AKITA determines the current stage of a case itself, as the first stage with outstanding work: no research questions, finds waiting for triage, running tools, unverified evidence, open hypotheses.

Stage identifiers used by the engine, the CLI and the LogVault `stage` field: `plan`, `recon`, `triage`, `collection`, `preservation`, `verification`, `analysis`, `report`. The CLI also accepts stage numbers 0–7.

## HUB layout

- Home page: C.A.T. modules grouped by category (clicking the logo returns to it).
- Top bar: stages 0–7 from left to right. Each stage shows the list of its assigned tools at the top; a click opens the tool.
- Left menu: Board, Notebook, LogVault, Tools, Sources (Services, Repositories), System (Browser), Console.

## Board

The Board is shown in the HUB and by the `akita status` and `akita board` commands.

- **Bar of eight stages** with counters. A click goes to the stage.
- **Methodological warnings**, for example: evidence without a positive verification should not feed the conclusions.
- **Tasks in three columns:** To do, In progress, Established. Tasks are dragged between columns. Every task has a stage and may have a tool with parameters. "Run" starts the tool in the background and moves the task to In progress. When the run finishes, the task moves to Established with its result by itself; on error it goes back to To do.
- **Pinned items:** `domain`, `ip`, `account`, `person`, `place`, `url`, `evidence`, `note`, `result` or `text`.
- **Running tools** and recent LogVault events.

## Chain of custody

- **Board storage:** the state lives in `%LOCALAPPDATA%\AKITA\board\<case>.json` (format `akita-board/1`).
- **Journal:** every change (task, triage decision, verification card, plan, pin) is written to LogVault with a `stage` field.
- **Stages of engine actions:** engine actions get a stage automatically too. Creating a case is plan, adding evidence and timestamps is preservation, a tool run is collection, and the report is report.
- **Report:** contains the section "Investigation process (Berkeley Protocol)". It lists the number of actions in each phase, the plan, hypotheses, triage decisions with their reasons and the evidence verification cards.

## Triage

The Berkeley Protocol requires an assessment before collection, to avoid excessive data gathering and to protect privacy. In AKITA:

- a "collect" or "reject" decision requires a reason;
- a "collect" decision creates a "Preserve: …" task in the Collection stage.

## Verification

An evidence verification card has the three dimensions from the Protocol:

1. Source: reliability A–F.
2. File: metadata, editing traces, hash match (description).
3. Content: place, time, consistency with other sources (description and information grade 1–6).

Verdict: `in progress`, `verified` or `rejected`.

## Ctrl+K palette

Available in the HUB and in the terminal mode. You paste a lead (e-mail, domain, login, phone, URL, IP, coordinates, Polish NIP, file hash) and AKITA:

- detects its type;
- suggests tools with ready parameters: run them or add them to the board;
- lets you send the lead to triage, pin it or save it in the journal.

## CLI cheat sheet

```text
akita case new "Case title"
akita plan set --question "Who is behind domain X?" --scope "domain X" --limits "public sources only"
akita plan hypothesis "The domain was registered by company Y"
akita plan status h-1a2b3c confirmed
akita status                          # Board in the terminal
akita suggest example.com             # tool suggestions
akita suggest example.com --run 1     # run the first one as a task
akita suggest jan@example.com --task  # all suggestions as tasks
akita task add "Identify the registrar" --tool rdap -p domain=example.com
akita task run t-1a2b3c
akita board
akita triage add https://example.com/contact --label "Contact page"
akita triage collect r-4d5e6f "relevant to question 1, public"
akita evidence add screenshot.png --source https://example.com
akita verify set 3f2a9c1b --source B --info 2 --content "consistent with RDAP" --verdict verified
akita pin add domain example.com --ref https://example.com
akita graph --format graphml -o graph.graphml   # for Gephi / yEd
akita report
akita sources --repos dnstwist        # open-source repository catalog
akita tui                             # full-screen mode
akita shell                           # console (advanced)
```

Every command accepts `--json` for scripting.

## HUB and CLI parity

Every engine method available to the HUB has a CLI counterpart. The map is `PARITY` in `engine/akita/cli_process.py`, and the `ParityTest` test (engine/tests/test_board.py) fails if a new HUB feature does not get a CLI command.

The exceptions are features of the browser itself: the tab list, cookies, containers and the on-page context menu.

## Full-screen mode (TUI)

`akita tui` uses the Textual library (MIT), installed together with the engine (`install.ps1` installs `akita-engine[tui]`). It has the tabs Board, Suggestions, Triage, Verification and Log, plus a command field (Ctrl+K):

- `task <title>`, `done <id>`, `doing <id>`, `todo <id>`, `run <id>`
- `triage <url>`, `collect <id> <reason>`, `reject <id> <reason>`
- `pin <text>`, `hypothesis <text>`, `question <text>`
- `verify <sha> B2 verified`, `report`

Any other text is treated as a lead and produces tool suggestions. Keys: 1–4 switch tabs, r refreshes, q quits.

## Migration from earlier data

Boards and data folders created by the Polish-language development builds are migrated automatically: `board.migrate_board()` maps the old stage ids, columns, verdicts, pin kinds and plan keys, and `core.migrate_home()` renames the data folders (for example `tablica` → `board`, `dowody` → `evidence`, `notatki` → `notes`).
