# Chain of custody

How AKITA shows that material has not changed since collection, who did what with it, and when.

## Summary

Three mechanisms work together:

1. **Content-addressed evidence store.** A file is stored under its SHA-256 hash, read-only.
2. **LogVault.** An append-only log where every entry contains the hash of the previous entry.
3. **RFC 3161 timestamps.** An external Time-Stamping Authority signs a hash together with the time.

Together they let a third party check, without trusting the investigator's machine, that a file existed at a given time and has not changed since, and that the record of actions is complete up to the timestamped point.

## Discussion

### Evidence store

When a file is added (by hand, from the HUB or as tool output), the engine:

1. computes its SHA-256;
2. copies it to `evidence/<first two characters>/<hash>`, checks the hash of the copy, and marks it read-only;
3. registers it in the `evidence` table (case, hash, size, original name, source, time);
4. writes an `evidence.add` entry to LogVault with `result_sha` = the hash.

The same file added twice is stored once and reported as a duplicate. `akita evidence verify` recomputes every hash.

What a hash proves: the bytes are the same as when they were hashed. What it does not prove: that the content is authentic, or that the file was not altered before collection. That is the job of [verification](../process/verification.md).

### LogVault

Each entry has the fields listed in [Data formats](../reference/data-formats.md). Its `hash` is the SHA-256 of the canonical JSON of the entry, which includes `prev`, the hash of the previous entry. The first entry points to 64 zeros.

Consequences:

- changing any field of any entry changes its hash, so the `prev` of the next entry no longer matches;
- deleting an entry breaks the link between its neighbours;
- inserting an entry in the middle requires recomputing every later hash.

SQLite triggers block `UPDATE` and `DELETE` on the table. That stops accidents and casual edits. It does not stop someone with full control of the machine from rewriting the database and recomputing the chain. The defence against that is the timestamp.

`akita log verify` recomputes the whole chain and exits with code 2 on a mismatch. `akita log export` prints the entries as JSON, so the check can be repeated with any tool that computes SHA-256 over canonical JSON.

### RFC 3161 timestamps

A timestamp request sends only a hash to a Time-Stamping Authority. The TSA returns a signed token binding that hash to its clock ([RFC 3161](https://www.rfc-editor.org/rfc/rfc3161)). AKITA stores the token as a `.tsr` evidence file and records a `stamp` entry.

Timestamping the **chain head** (`akita stamp log`) fixes the whole log up to that entry: to rewrite an earlier entry, an attacker would have to produce a different chain with the same head hash, which SHA-256 makes infeasible. Timestamping a **file** fixes that file alone.

`akita stamp verify` checks the stored tokens against the recorded hashes and, when OpenSSL is available, verifies the TSA signature with the CA certificates in `AKITA_HOME/tsa/<name>/`.

### Tool runs

A run produces a `_manifest.json` with the tool, version, parameters, argv, route, sandbox, exit code, duration and the hash of every output file. The manifest is stored as evidence and its hash is the `result_sha` of the `tool.run` entry. So the log entry proves the manifest, and the manifest proves the files. With `tsa_auto` enabled the manifest is also timestamped.

### Notes

Notes are ordinary Markdown files, so they can be edited outside AKITA. The engine writes the hash of every version it saves to LogVault. A note changed outside AKITA no longer matches its last logged hash; save it through AKITA (`akita note edit` or the Notebook) to record the new version.

### What is and is not evidence

| item | in the evidence store | logged |
|---|---|---|
| files added by hand or from the HUB | yes | `evidence.add` |
| tool output files and the run manifest | yes | `tool.run`, `evidence.add` |
| timestamp tokens (`.tsr`) | yes | `stamp` |
| reports | yes | `tool.run` (stage `report`) |
| notes | no (files in the notes folder) | hash of each saved version |
| board state (tasks, triage, cards) | no (`board/<case>.json`) | every change, with its content |
| browsing outside AKITA | no | no; record important searches in the journal |

## Primary sources

- RFC 3161, Internet X.509 Public Key Infrastructure Time-Stamp Protocol (TSP): <https://www.rfc-editor.org/rfc/rfc3161>
- FIPS 180-4, Secure Hash Standard (SHA-256): <https://csrc.nist.gov/pubs/fips/180-4/upd1/final>
- Berkeley Protocol, ch. VI, section D "Preservation", p. 60: <https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf>
- Design decision: [ADR-008 Evidence and register](design-decisions.md)
