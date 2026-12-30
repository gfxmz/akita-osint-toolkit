# Stage 7 — Report

Present the conclusions with references to the evidence and a record of how they were reached.

## Purpose (Berkeley Protocol)

The Protocol devotes a separate chapter to reporting: findings must be accurate, state the level of certainty, describe the methods and reference the underlying evidence ([Berkeley Protocol, ch. VII "Reporting on findings", p. 69](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). The report closes the intelligence cycle with dissemination.

## In the HUB

Open stage **7 Report** and choose **Generate report**. AKITA writes `report.md` and `report.html` and stores both as evidence.

The report contains:

- the plan: questions, scope, limits and hypotheses with their status;
- the section "Investigation process (Berkeley Protocol)": number of actions per stage, triage decisions with reasons, verification cards;
- tool runs with findings and relations;
- evidence with SHA-256 hashes and RFC 3161 timestamps;
- the LogVault extract of the case.

## In the CLI

```
akita report
akita stamp log            # timestamp the chain head after building the report
akita graph --format graphml -o graph.graphml
akita log export > logvault.json
```

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`report`](../reference/tools/report.md) | Case report (Markdown + HTML): Collects runs, findings, relations, evidence with SHA-256 checksums, RFC 3161 timestamps and the log into report.md and report.html (saved as evidence). | none |
<!-- /generated -->

See [Export and share results](../how-to/export-and-share.md).

## What goes to LogVault

The report build is a `tool.run` entry with stage `report`; both report files are evidence with their own hashes.

## Methodological warnings

- The generated report is the factual base. Conclusions, their certainty and the reasoning are your text: write them in a note and reference evidence by hash.
- State certainty in words that match the grades ("probably", "cannot be confirmed"), and say what would change the conclusion.
- Describe limitations: sources not accessible, tools that failed, routes used, period covered.
- Check the report for personal data of uninvolved persons before sharing it. The log references in the report can contain URLs of rejected items.
- Build the report, then timestamp the chain head, so the timestamp covers the report entry.

## Example from the tutorial

The tutorial generates the report, opens `report.html` and timestamps the log head. The report shows one question, one confirmed hypothesis, one triage decision and one verified evidence item.
