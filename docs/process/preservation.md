# Stage 4 — Preservation

Keep collected material unchanged and prove that it is unchanged.

## Purpose (Berkeley Protocol)

Preservation keeps digital items intact and accessible over time and documents their chain of custody, so their authenticity can be shown later ([Berkeley Protocol, ch. VI, section D, p. 60](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). In AKITA most of this stage is automatic; the work left to you is checking and timestamping. Background: [Chain of custody](../explanation/chain-of-custody.md).

| mechanism | what it gives |
|---|---|
| SHA-256 evidence store | Every file is stored under its own hash, read-only. Any change of content changes the hash. |
| LogVault hash chain | Every action is an entry containing the hash of the previous one; entries cannot be updated or deleted. |
| RFC 3161 timestamps | A Time-Stamping Authority signs a hash with its time, proving the data existed at that moment ([RFC 3161](https://www.rfc-editor.org/rfc/rfc3161)). |

## In the HUB

- **Stage 4 Preservation** and the **LogVault** tab: the log of the case, chain check, "RFC 3161 timestamp" of the chain head.
- **Evidence** list: hash, size, original name, source; integrity check of all files.

## In the CLI

```
akita evidence list
akita evidence verify          # recompute the hash of every file
akita log verify               # recompute the whole hash chain
akita stamp log                # timestamp the chain head (default TSA: freetsa)
akita stamp file capture.png   # timestamp one file or evidence item (path or SHA-256)
akita stamp list
akita stamp verify             # check stored timestamps, with OpenSSL when available
akita log export > logvault.json
```

`verify` commands exit with code 2 when they find a problem, so they can be used in scripts.

To timestamp every run manifest automatically, set `"tsa_auto": true` in [settings](../reference/settings.md).

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`filelab`](../reference/tools/filelab.md) | FileLab — file metadata and fingerprint: Type signature, checksums, EXIF (including GPS and serial numbers), XMP (AI markers), C2PA, PDF/Office metadata, strings. | none |
<!-- /generated -->

See also [Timestamp evidence](../how-to/timestamp-evidence.md).

## What goes to LogVault

- `evidence.add` for every new file (name, size, source; `result_sha` = file hash), stage `preservation`;
- `stamp` entries with the TSA, the stamped hash and the hash of the `.tsr` token, which is itself stored as evidence.

## Methodological warnings

- A hash proves that a file has not changed since it was hashed. It says nothing about whether the content is authentic; that is [verification](verification.md).
- A timestamp proves that a hash existed at a time. Timestamping the chain head covers every earlier entry at once; do it at the end of each working session and before sharing results.
- A timestamp request sends only the hash to the TSA, never the file. It is still a network request to a third party; it reveals that you hold some data at that time.
- Keep a copy of `AKITA_HOME` outside the working machine ([Data folders](../reference/data-folders.md)). Integrity is worth nothing if the only copy is lost.
- Do not edit files in `evidence/`. Work on copies; add a derived file as new evidence and describe its origin.

## Example from the tutorial

After collection the tutorial runs `akita evidence verify`, `akita log verify` and `akita stamp log`, then shows the `.tsr` item in the evidence list.
