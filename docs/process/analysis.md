# Stage 6 — Analysis

Put the verified material together to answer the research questions and test the hypotheses.

## Purpose (Berkeley Protocol)

Investigative analysis interprets the verified information to answer the questions of the investigation, and identifies gaps and alternative explanations ([Berkeley Protocol, ch. VI, section F, p. 65](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). In AKITA analysis works on the relations found by tools, the pins on the Board, the notes and the hypotheses from the [plan](plan.md).

## In the HUB

- **Stage 6 Analysis**: the case relation graph (accounts, domains, IP addresses, persons, places, evidence) built from tool results and pins.
- **Map**: places and coordinates from tools and pins.
- **Notebook**: Markdown notes with YAML frontmatter, compatible with Obsidian; daily journal.
- **Plan**: change hypothesis status to `confirmed` or `refuted`.

## In the CLI

```
akita graph                                     # tree view in the terminal
akita graph --format graphml -o graph.graphml   # for Gephi or yEd
akita graph --format dot -o graph.dot           # for Graphviz
akita note new "Who operates example.com" --body "..."
akita note list
akita note edit who-operates-example-com.md
akita plan status h-1a2b3c confirmed
akita status
```

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`chainlab`](../reference/tools/chainlab.md) | ChainLab — cryptocurrency address: Validates Bitcoin (Base58/bech32) and Ethereum addresses, balance, recent transactions and flow relations (Blockstream, Blockscout). | direct, proxy, tor |
| [`patternlab`](../reference/tools/patternlab.md) | PatternLab — identifiers in text or a file: Finds e-mails, phones, PESEL, NIP, REGON, KRS, ID cards, IBAN, payment cards, IMEI, VIN, GPS, IP, URL, crypto addresses and MRZ — with checksum validation. | none |
| [`telegram-network`](../reference/tools/telegram-network.md) | Telegram — network analysis (offline): gfxmz/telegram-scraper analyze_network.py on a telegram-crawl run: rankings, communities, HTML graph, Gephi export. | none |
| [`corpscope`](../reference/tools/corpscope.md) | CorpScope — companies worldwide (GLEIF, sanctions): GLEIF search (LEI, parent companies), optionally OpenSanctions (key), links to OpenCorporates, ICIJ, Companies House and sanctions lists. | direct, proxy, tor |
| [`guardian`](../reference/tools/guardian.md) | Guardian — emergency services and shelter nearby: Nearest police, hospital, ambulance, fire station, AED, shelters, pharmacies and diplomatic missions (OpenStreetMap). | direct, proxy, tor |
| [`linkook`](../reference/tools/linkook.md) | Linkook — linked accounts (graph): Finds accounts and follows links between profiles to discover further identities. Source: awesome-osint-repos (MIT licence). | direct |
| [`geoquery`](../reference/tools/geoquery.md) | GeoQuery — nearby objects (Overpass): OpenStreetMap objects by tag within a radius of a point, sorted by distance. | direct, proxy, tor |
<!-- /generated -->

## What goes to LogVault

- every note save: `note.edit` or `note.new` with the hash of the saved version;
- hypothesis status changes, stage `plan`;
- pins added or removed;
- analysis tool runs as `tool.run`.

## Methodological warnings

- Use only verified material for conclusions. Unverified items can point to gaps; mark them as such.
- An edge in the graph means "a tool or a pin connected these", not "these are related in reality". Check what each relation type means on the tool page.
- Test competing hypotheses against all evidence, and look for evidence that would refute each, not only confirm it (analysis of competing hypotheses).
- Absence of evidence is a finding only if you searched where it should have been. Record searches with no result.
- Write the reasoning in notes, citing evidence by hash. The report builds on them.

## Example from the tutorial

The graph links example.com to the IANA RDAP record and the verified IANA page. The note "Who operates example.com" cites both; the hypothesis is set to `confirmed`.
