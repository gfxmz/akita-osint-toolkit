# Export and share results

Hand over findings with enough material for others to check them.

## When to use it

At the end of a case or a milestone: for a supervisor, a reviewer, an editor or a court.

## Prerequisites

Verification cards are filled and the conclusions are written in a note ([Report](../process/report.md)).

## Steps

1. **Report** in Markdown and HTML, stored as evidence (HUB: stage 7 → **Generate report**):

   ```
   akita report
   ```

2. **Timestamp** the chain head after the report, so that the timestamp covers it:

   ```
   akita stamp log
   ```

3. **LogVault** export (HUB: **LogVault** → **Export JSON**):

   ```
   akita log export > logvault.json
   ```

4. **Relation graph** for Gephi or yEd (GraphML), Graphviz (DOT) or scripts (JSON):

   ```
   akita graph --format graphml -o graph.graphml
   ```

5. **Evidence:** list the hashes and copy the files you share from `AKITA_HOME\evidence\<aa>\<sha256>`:

   ```
   akita evidence list
   ```

6. Package the report, the log export, the graph, the `.tsr` tokens and the shared evidence files together.

## Expected result

A package that lets a reviewer recompute the file hashes, the LogVault chain and check the timestamp of its head ([Chain of custody](../explanation/chain-of-custody.md)).

## When something fails

- The report contains personal data of uninvolved persons: remove it from the shared copy (a derived document) and say so; never edit the evidence store.
- The recipient cannot verify `.tsr` tokens: they need OpenSSL and the TSA's CA certificate; tell them which TSA was used.
