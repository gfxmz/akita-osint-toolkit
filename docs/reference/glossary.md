# Glossary

Terms as they appear in the HUB, the CLI and the engine. Identifiers in `code` are the values stored in data files.

| term | meaning |
|---|---|
| Admiralty scale | Two-part reliability grade: source A–F (A completely reliable … E unreliable, F cannot be judged) and information 1–6 (1 confirmed by other sources … 5 improbable, 6 cannot be judged). Used on [verification](../process/verification.md) cards. |
| AKITA_HOME | Data folder of the engine. Windows: `%LOCALAPPDATA%\AKITA`; other systems: `$XDG_DATA_HOME/akita`. Overridden by the `AKITA_HOME` variable. See [Data folders](data-folders.md). |
| Berkeley Protocol | Berkeley Protocol on Digital Open Source Investigations (OHCHR and UC Berkeley Human Rights Center, 2022), the methodological basis of the stages. See [Methodology](../explanation/methodology.md). |
| Board | Case overview: tasks in three columns, pinned items, current stage and warnings. State in `board/<case>.json`, format `akita-board/1`. |
| Case | Unit of an investigation, identified by a `slug`. One case is active at a time (`akita case use`). |
| Chain head | Hash of the newest LogVault entry. Timestamping it (`akita stamp log`) anchors the whole log in time. |
| Column | Task state on the Board: `todo` (To do), `doing` (In progress), `done` (Established). |
| Established | The Board column for tasks whose result is accepted; the stored id is `done`. |
| Evidence | A file stored in the evidence store, addressed by its SHA-256 hash, read-only, registered in the `evidence` table and in LogVault. |
| Finding | Something found during reconnaissance that waits for a triage decision. |
| Hash chain | Each LogVault entry contains the hash of the previous one (`prev`); the first entry points to 64 zeros. Changing any entry breaks every later hash. |
| Hypothesis | Statement under test in the plan, with status `open`, `confirmed` or `refuted`. |
| HUB | The LibreWolf extension (`hub@akita-cat`), the graphical interface of AKITA. |
| Job | A background tool run (`akita tool start`), state in `jobs/<id>.json`. |
| Lead | A clue worth following; recorded as a task, a pin or a triage item. |
| LogVault | Append-only register of all actions (SQLite table `log` with triggers that block updates and deletes), verified by `akita log verify`. |
| Manifest | `_manifest.json` written after every run: tool, version, parameters, argv, exit code, route, sandbox, files with SHA-256. Itself stored as evidence. |
| Native messaging | The channel between LibreWolf and the engine: the browser starts the host process and exchanges length-prefixed JSON over stdin/stdout. No ports are opened. See [RPC](rpc.md). |
| Pin | An item fixed on the Board: `note`, `evidence`, `url`, `person`, `account`, `domain`, `ip`, `place`, `result`, `text`. |
| Route | Network path of a tool: `direct`, `proxy`, `tor` or `none` (offline). See [Use Tor or a proxy](../how-to/use-tor-or-proxy.md). |
| Run | One execution of a tool; its files are in `runs/<case>/<job>/` and become evidence. |
| Runner | The engine component that executes allow-listed tools without a shell, in their own venv, inside a Windows Job Object. |
| Secret | API key or session stored in the Windows Credential Manager as `AKITA/<group>/<NAME>`; passed to the tool environment, never logged. |
| Stage | One of eight process steps: `plan`, `recon`, `triage`, `collection`, `preservation`, `verification`, `analysis`, `report` (numbers 0–7). |
| Task | A Board item with title, stage, column, optional tool and input. |
| Triage | Stage 2: decide `collect` or `rejected` for each finding, with a reason (relevance, proportionality, privacy). |
| TSA | Time-Stamping Authority issuing RFC 3161 tokens (`freetsa`, `digicert`, `sectigo`). The token is saved as a `.tsr` evidence file. |
| Verdict | Result of a verification card: `in progress`, `verified`, `rejected`. |
