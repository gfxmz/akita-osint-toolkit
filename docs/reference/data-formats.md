# Data formats

## LogVault entry

SQLite table `log`. Updates and deletes are blocked by triggers.

| field | meaning |
|---|---|
| `seq` | Sequence number. |
| `ts` | Time (UTC, ISO 8601). |
| `case_slug` | Case, or empty for global actions. |
| `actor` | Operating-system user. |
| `action` | e.g. `case.new`, `evidence.add`, `tool.run`, `note.edit`, `stamp`. |
| `tool`, `tool_version` | Who wrote the entry (`akita-engine`, `akita-hub`, a tool id). |
| `params` | Canonical JSON of the parameters; includes `stage`. |
| `result_sha` | SHA-256 of the result (evidence, manifest). |
| `prev` | Hash of the previous entry (`0` × 64 for the first). |
| `hash` | SHA-256 of the canonical JSON of all fields above except `seq`. |

Canonical JSON: keys sorted, separators `,` and `:`, UTF-8 without escaping. `akita log export` prints all entries as JSON; the chain can be recomputed independently from that output.

## _manifest.json

Written in the run folder after every tool run and stored as evidence; its hash is the `result_sha` of the `tool.run` entry.

```json
{
  "job": "…", "tool": "dns", "tool_version": "…",
  "params": {"host": "example.com"}, "argv": ["-m", "akita.builtin", "dns", "example.com"],
  "exit": 0, "timeout": false, "cancelled": false, "seconds": 0.4,
  "network": "direct", "route": "direct", "sandbox": {…},
  "files": [{"file": "result.json", "sha256": "…", "size": 312}]
}
```

## akita-board/1

`board/<case>.json`: `format`, `plan` (`questions`, `scope`, `hypotheses`, `limits`), tasks, pins, triage items and verification cards. Boards from older builds (Polish keys) are migrated on load.

## result.json (built-in tools)

Written by built-in tools to the run folder (stdout of `python -m akita.t <tool>`):

| key | meaning |
|---|---|
| `results` (or `findings`) | list of records; shown as the table in the HUB and by `akita tool result` |
| `relations` | list of `{from, relation, to, source}` for the case graph |
| other simple fields | summary cards |

The small network helpers (`dns`, `rdap`, `crtsh`, `headers`) write their own flat JSON; see their tool pages.

## report.json (IPScope)

`findings` (`source`, `field`, `value`), `relations`, and `summary` with target, type, sources, errors, sections, timing and per-source errors.

## Job file

`jobs/<id>.json`: `id`, `tool`, `tool_version`, `case`, `params`, `argv`, `network`, `route`, `sandbox`, `out` (run folder), `status` (`prepared`, `queued`, `running`, `cancelling`, then `done`, `failed`, `timeout` or `cancelled`), `error` for failed jobs, `exit`, `seconds`, `files`, `manifest_sha`, `log_seq`, and `stamp` when the manifest was timestamped.

## Timestamp token

The `.tsr` file is the DER-encoded RFC 3161 `TimeStampResp` returned by the TSA, stored as evidence. The `stamp` LogVault entry records the TSA, the stamped hash and the hash of the token. Check it independently with `openssl ts -reply -in file.tsr -text`.

## Graph export

`akita graph --format graphml|dot|json` exports the case relation graph: nodes are values (domains, IP addresses, accounts, evidence…), edges are `relations` from tool results and pins. GraphML opens in Gephi and yEd, DOT in Graphviz.
