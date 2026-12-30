# Stage 3 — Collection

Capture the material chosen in triage in a form that can be preserved and verified later.

## Purpose (Berkeley Protocol)

Collection is the capture of online content in a way that keeps its integrity and records how, when and by whom it was captured ([Berkeley Protocol, ch. VI, section C, p. 58](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). The Protocol's online data collection form (annex IV, p. 86) lists the details to record; in AKITA most of them are recorded automatically in the run manifest and in LogVault.

## In the HUB

- **Board.** "Preserve: …" tasks created by triage. Run them or attach the result.
- **Context menu on a page.** "Screenshot of the view as evidence" (visible area), "Save page HTML as evidence", "PageLab — analyse page", "Trace link (LinkScope)", "Selection to journal". The file is added as evidence with the page URL as its source.
- **PageLab.** Page content, links, metadata and resources of the open tab. Page access is requested at runtime only when PageLab is used.
- **Stage 3 Collection.** Collection tools: archived URLs, gallery and video metadata, Telegram channel history, documents converted to text.

Every file saved this way goes straight into the evidence store; there is no separate "save" step.

## In the CLI

```
akita task list
akita task run t-1a2b3c                  # run the tool assigned to a "Preserve" task
akita tool start waymore -p url=example.com
akita tool status <job>                  # progress and latest output
akita tool result <job>                  # first data file as a table
akita evidence add capture.png --source https://example.com/contact
akita evidence list
```

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`linkscope`](../reference/tools/linkscope.md) | LinkScope — redirect chain and time from identifiers: Follows redirects (HTTP and meta refresh), detects tracking parameters, decodes time from X/Twitter, Discord, TikTok, Instagram identifiers and Unix timestamps. | direct, proxy, tor |
| [`trafilatura`](../reference/tools/trafilatura.md) | Trafilatura — clean text and page metadata: Extracts the main content, author, date and metadata — material for text analysis. Source: awesome-osint-repos (Apache-2.0 licence). | direct |
| [`waymore`](../reference/tools/waymore.md) | Waymore — archived URLs of a domain: Collects URLs from the Wayback Machine, Common Crawl, AlienVault OTX and URLScan. Source: awesome-osint-repos (MIT licence). | direct |
| [`gallery-dl`](../reference/tools/gallery-dl.md) | gallery-dl — gallery/profile metadata: Prints media metadata from hundreds of services (without downloading files). Source: awesome-osint-repos (GPL-2.0 licence). | direct |
| [`videolab`](../reference/tools/videolab.md) | VideoLab — video metadata (yt-dlp): Video metadata from YouTube, X, TikTok, Telegram and ~1800 other sites without downloading the content (yt-dlp --dump-json). | direct, proxy, tor |
| [`telegram-fetch`](../reference/tools/telegram-fetch.md) | Telegram — full history of listed channels: gfxmz/telegram-scraper fetch_raw.py: raw data (34 columns, SPEC_DATA_FORMAT.md). Requires API_ID, API_HASH and ideally TG_SESSION_STRING (akita tool login telegram-fetch). Route: direct only (Telethon does not use proxies from environment variables). | direct |
| [`nitter`](../reference/tools/nitter.md) | Nitter — X/Twitter posts by hashtag: gfxmz/nitter-scraper: fast HTTP path with a Selenium (Chrome) fallback. Output CSV + JSONL with NLP-ready features. Check healthy instances: https://status.d420.de/ | direct, proxy, tor |
| [`markitdown`](../reference/tools/markitdown.md) | MarkItDown — document to Markdown: Converts office documents and PDFs to Markdown for further analysis. Source: awesome-osint-repos (MIT licence). | none |
| [`headers`](../reference/tools/headers.md) | HTTP headers | direct |
| [`socid`](../reference/tools/socid.md) | socid-extractor — identifiers from a profile: Extracts identifiers (uid, creation dates, linked accounts) from a public profile page. Source: awesome-osint-repos (GPL-3.0 licence). | direct |
<!-- /generated -->

`gallery-dl` and `videolab` read metadata only; save the media itself with the context menu or by adding the file as evidence.

## What goes to LogVault

For every tool run, in one entry `tool.run` (stage `collection`):

- tool id and version, parameters, argv, route, sandbox, exit code, duration;
- `result_sha` = SHA-256 of `_manifest.json`, which lists every output file with its SHA-256.

Each output file is also registered as evidence (`evidence.add`, stage `preservation`) with the source `runner:<tool>:<job>`. Files added by hand or from the HUB get their own `evidence.add` entry with the source you give.

## Methodological warnings

- Collect the original where possible (the file, the HTML, the video) and not only a screenshot. A screenshot shows what you saw; the original allows file analysis.
- Write the source precisely: the full URL, not the domain. For an item without a URL, describe where it came from.
- Collect the context too: the post together with its date, author and surrounding thread.
- A collection tool sees the page as its route sees it (country, language, logged-in or not). Record the route when it matters (it is in the manifest).
- Collecting is not verifying. Collected material goes to [preservation](preservation.md) and [verification](verification.md) before it can support conclusions.

## Example from the tutorial

The tutorial runs the "Preserve: IANA page" task with `trafilatura`, then takes a screenshot of the view and saves the page HTML from the context menu. Both land in the evidence list with their hashes.
