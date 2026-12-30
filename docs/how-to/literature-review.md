# Run a systematic literature review

Get legal Open Access full texts, complete metadata and citation candidates for a corpus.

## When to use it

Stage 0 of a case (what is already known), or a research project that needs a systematic review.

## Prerequisites

- A Scopus export (CSV) or a CSV with a DOI column.
- An e-mail address for the polite pools of the scholarly APIs.
- Optional keys: `CORE_API_KEY`, `SCOPUS_API_KEY`.

## Steps

1. Install the tools (one repository serves all three):

   ```
   akita tool install slr-oa
   akita secret set slr CORE_API_KEY        # optional
   ```

2. **Full texts** ([slr-oa](../reference/tools/slr-oa.md)) with filters:

   ```
   akita tool run slr-oa -p csv=C:\data\scopus.csv -p email=me@example.org -p year_from=2015 -p abstracts=yes
   ```

   Check `download_log.csv` and `missing_articles.csv` in the run folder.

3. **Metadata** for a bare DOI list ([slr-metadata](../reference/tools/slr-metadata.md)):

   ```
   akita tool run slr-metadata -p csv=C:\data\doi.csv -p email=me@example.org
   ```

4. **Snowballing** ([slr-snowball](../reference/tools/slr-snowball.md)), backward or forward:

   ```
   akita tool run slr-snowball -p csv=C:\data\corpus.csv -p email=me@example.org -p direction=backward
   ```

5. Screen the candidates against your inclusion criteria and record the decisions in a note.

## Expected result

PDFs and CSV files in run folders, each hashed and logged, plus lists of what could not be found.

## When something fails

- Many missing articles: they have no legal Open Access version. AKITA does not use shadow libraries; request the paper from the authors or your library.
- Wrong metadata for some DOIs: check against the publisher page and correct your corpus file by hand.
