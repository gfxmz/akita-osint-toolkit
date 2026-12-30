# Stage 2 — Triage

Decide for every finding whether it is worth collecting, and write down why.

## Purpose (Berkeley Protocol)

The Protocol requires a "preliminary assessment" before collection: is the material relevant to the investigation, and is collecting it justified ([Berkeley Protocol, ch. VI, section B, p. 57](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). Collecting everything creates privacy risks and buries the relevant material. The data minimisation principle of the GDPR points the same way: personal data must be "adequate, relevant and limited to what is necessary" ([GDPR, art. 5(1)(c)](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).

Each decision is judged on three criteria:

| criterion | question |
|---|---|
| Relevance | Does the item help answer a research question from the [plan](plan.md)? |
| Proportionality | Is collecting it justified given its intrusiveness and the aim of the case? |
| Privacy | Does it contain data on uninvolved persons, minors or special categories? Can a narrower capture do? |

## In the HUB

1. Send findings to triage: Ctrl+K → "Send to triage" (also for a selection analysed with "AKITA: analyse selection" from the context menu), or the **Triage** stage form (URL or description, label, source).
2. Open stage **2 Triage**. Each item waits as `pending`.
3. Choose **Collect** or **Reject** and give a reason. A reason is required.
4. **Collect** creates a task "Preserve: …" in the [Collection](collection.md) stage.

The stage tools give a quick look before deciding: lookalike domains, response headers, the redirect chain, the main text of the page.

## In the CLI

```
akita triage add https://example.com/contact --label "Contact page" --source "rdap result"
akita triage list
akita triage collect r-4d5e6f "relevant to question 1; public page, no personal data"
akita triage reject  r-7a8b9c "outside scope: third-party forum, private persons"
```

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`safecheck`](../reference/tools/safecheck.md) | SafeCheck — lookalike domains (typosquatting): Generates typos, homoglyphs, other TLDs and prefixes, checks which exist (DoH A/MX) and compares them with the CERT Polska warning list. | direct, proxy, tor |
| [`headers`](../reference/tools/headers.md) | HTTP headers | direct |
| [`linkscope`](../reference/tools/linkscope.md) | LinkScope — redirect chain and time from identifiers: Follows redirects (HTTP and meta refresh), detects tracking parameters, decodes time from X/Twitter, Discord, TikTok, Instagram identifiers and Unix timestamps. | direct, proxy, tor |
| [`trafilatura`](../reference/tools/trafilatura.md) | Trafilatura — clean text and page metadata: Extracts the main content, author, date and metadata — material for text analysis. Source: awesome-osint-repos (Apache-2.0 licence). | direct |
<!-- /generated -->

These tools give a look at a finding without registering it as collected material.

## What goes to LogVault

- `triage.add` with the reference, label and source;
- `triage.decide` with the decision and the reason, stage `triage`;
- the "Preserve" task created by a collect decision.

The report lists all triage decisions with their reasons in the section "Investigation process (Berkeley Protocol)".

## Methodological warnings

- A rejected item stays in the log as a reference (URL or description). Do not paste personal data into the description of an item you reject.
- "Might be useful later" is not a reason. If relevance is unclear, record that and decide again after the next reconnaissance round.
- Triage previews are network requests to the source. For sensitive targets choose the route before previewing.
- Volatile content (stories, posts likely to be deleted) can justify a quick collect decision; record the volatility as part of the reason.

## Example from the tutorial

The RDAP record of example.com links to the IANA page. The tutorial sends that page to triage and collects it with the reason "answers question 1; public organisational page".
