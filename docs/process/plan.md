# Stage 0 — Plan

Define what the investigation must answer, what it covers and where it stops, before any searching starts.

## Purpose (Berkeley Protocol)

The Berkeley Protocol treats preparation as a separate part of the work and asks for an online investigation plan: objectives, scope, the legal and ethical framework, security and the tools to be used ([Berkeley Protocol, ch. V "Preparation", section C, p. 46; template in annex I, p. 83](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). AKITA adds planning as stage 0 from the intelligence cycle, where planning and direction come before collection ([ODNI, How the IC works](https://www.intelligence.gov/how-the-ic-works)).

A plan in AKITA has four parts:

| part | meaning |
|---|---|
| Research questions | What the case must answer. Every later task should serve one of them. |
| Scope | Which persons, accounts, domains, places and period are covered. |
| Limits | Legal and ethical boundaries, e.g. "public sources only", "no contact with persons", "no fake accounts". |
| Hypotheses | Testable statements, each with status `open`, `confirmed` or `refuted`. |

## In the HUB

1. Create or select a case (**Case:** selector and **+ new** in the top bar).
2. Open stage **0 Plan** in the stage bar.
3. Enter the research questions (one per line), the scope and the limits, then save.
4. Add hypotheses. Change their status later, during [analysis](analysis.md).

The top of the stage shows the planning tools. The Board marks the plan as outstanding work while there are no research questions.

## In the CLI

```
akita case new "Domain example.com"
akita plan set --question "Who operates example.com?" --question "Since when?" \
               --scope "example.com and its subdomains, 2020–2026" \
               --limits "public sources only; no contact with persons"
akita plan hypothesis "The domain is operated by IANA"
akita plan show
akita plan status h-1a2b3c confirmed       # later, in the analysis stage
```

`--question` is repeatable and replaces the whole list.

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`slr-oa`](../reference/tools/slr-oa.md) | SLR — legal Open Access full texts from a Scopus export / DOI list: gfxmz/slr-scripts oa-slr-tools.py: Unpaywall → arXiv → OpenAlex → Semantic Scholar → Europe PMC → CORE → BASE → OpenAIRE. Validates PDFs, writes download_log.csv and missing_articles.csv. | direct, proxy, tor |
| [`slr-metadata`](../reference/tools/slr-metadata.md) | SLR — bibliometric metadata from a DOI list: gfxmz/slr-scripts oa-slr-metadata.py: rebuilds a Scopus-style record from a bare DOI list. | direct, proxy, tor |
| [`slr-snowball`](../reference/tools/slr-snowball.md) | SLR — citation snowballing (OpenAlex / Semantic Scholar): gfxmz/slr-scripts snowball.py: candidates from backward and forward citations. | direct, proxy, tor |
| [`multisearch`](../reference/tools/multisearch.md) | MultiSearch — 69 search engines at once: Links to 69 search engines from the C.A.T. catalogue (general, social, code, documents, archives) plus Wikipedia suggestions. | direct, proxy, tor |
<!-- /generated -->

See [Run a systematic literature review](../how-to/literature-review.md).

## What goes to LogVault

- `case.new` with stage `plan`;
- every plan save and every hypothesis added or changed, with the full new value and stage `plan`.

The plan in force at any moment can therefore be reconstructed from the log, including questions that were later dropped.

## Methodological warnings

- Write questions that evidence can answer. "Is X a propagandist?" is not testable; "Which accounts republished the article within 24 hours?" is.
- Record limits before collecting. Limits written afterwards cannot justify earlier decisions.
- Hypotheses steer the search; state competing ones to avoid confirmation bias.
- Changing the plan is normal (the process is a cycle). Do not delete old questions silently; the log keeps them anyway, so explain the change in the journal (`akita note add`).

## Example from the tutorial

The [first case](../getting-started/first-case.md) asks "Who operates example.com?" with the scope "example.com, public registration data" and the hypothesis "The domain is operated by IANA".
