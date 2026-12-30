# Stage 5 — Verification

Establish whether the source is reliable, whether the file is what it claims to be, and whether its content is true.

## Purpose (Berkeley Protocol)

The Protocol divides verification into three parts: the source (who created or published the item), the technical analysis of the file, and the analysis of the content, including place and time ([Berkeley Protocol, ch. VI, section E, p. 62](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). AKITA records all three on a verification card attached to an evidence item.

Source and information are graded separately on the Admiralty scale, also known as the NATO system of evaluation; the definitions follow appendix B of [US Army FM 2-22.3](https://www.marines.mil/Portals/1/Publications/FM%202-22.3%20%20Human%20Intelligence%20Collector%20Operations_1.pdf) (background: [Methodology](../explanation/methodology.md)):

| source | reliability | | information | credibility |
|---|---|---|---|---|
| A | completely reliable | | 1 | confirmed by other sources |
| B | usually reliable | | 2 | probably true |
| C | fairly reliable | | 3 | possibly true |
| D | not usually reliable | | 4 | doubtful |
| E | unreliable | | 5 | improbable |
| F | reliability cannot be judged | | 6 | truth cannot be judged |

The two grades are independent: a reliable source can pass on doubtful information (B4), and an unknown source can publish confirmed information (F1).

## In the HUB

Open stage **5 Verification**. Each evidence item has a card:

1. **Source**: grade A–F.
2. **File**: metadata, editing traces, hash match (free text).
3. **Content**: place, time, consistency with other sources (free text) and grade 1–6.
4. **Verdict**: `in progress`, `verified` or `rejected`, with a note.

The Board warns when evidence without a positive verification is used in conclusions.

## In the CLI

```
akita verify list
akita verify set 3f2a9c --source B --info 2 \
      --file "EXIF removed by the platform; hash matches the archived copy" \
      --content "shadows consistent with 10:00 local time; landmarks match OSM" \
      --verdict verified --note "see note geolocation.md"
```

`sha` accepts the first 6 or more characters of the evidence hash.

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`filelab`](../reference/tools/filelab.md) | FileLab — file metadata and fingerprint: Type signature, checksums, EXIF (including GPS and serial numbers), XMP (AI markers), C2PA, PDF/Office metadata, strings. | none |
| [`lenslab`](../reference/tools/lenslab.md) | LensLab — reverse image search: Links to Google Lens, Yandex, Bing, TinEye, Baidu, Sogou, SauceNAO and image analysis tools. | none |
| [`factlab`](../reference/tools/factlab.md) | FactLab — fact-checking services: Links to Google Fact Check, Demagog, AFP Sprawdzam, Konkret24, EUvsDisinfo and others; warns about sanctioned media domains. | none |
| [`timelab`](../reference/tools/timelab.md) | TimeLab — page history in web archives: Wayback Machine (CDX, content changes by year), Arquivo.pt, archive.today and saving the current version. | direct, proxy, tor |
| [`gnomon`](../reference/tools/gnomon.md) | Gnomon — Sun, shadow and Moon: Sun position, shadow direction and length at a given time, daily course, sunrise/sunset, Moon phase — for chronolocating photos. | direct, proxy, tor |
| [`shadowfinder`](../reference/tools/shadowfinder.md) | ShadowFinder — geolocation from shadow length: Bellingcat: map of possible locations based on object height, shadow length and time. Source: awesome-osint-repos (MIT licence). Downloads a time-zone grid on first run. | direct |
| [`raylab`](../reference/tools/raylab.md) | RayLab — distances, bearings and triangulation: Distances and azimuths between points, bearing intersections (`lat, lon @ azimuth`), estimated position and spread. | none |
| [`geoconvert`](../reference/tools/geoconvert.md) | GeoConvert — coordinate conversion: DD, DMS, DM, UTM, geohash, address from Nominatim and links to 9 maps (OSM, Google, Mapillary, Geoportal, Sentinel). | direct, proxy, tor |
| [`stamp`](../reference/tools/stamp.md) | Stamp — e-mail header analysis: Server route (Received) with delays, SPF/DKIM/DMARC/ARC, sender domain mismatches, mail client and hidden markers; relations for the graph. | none |
| [`safecheck`](../reference/tools/safecheck.md) | SafeCheck — lookalike domains (typosquatting): Generates typos, homoglyphs, other TLDs and prefixes, checks which exist (DoH A/MX) and compares them with the CERT Polska warning list. | direct, proxy, tor |
| [`traceroute`](../reference/tools/traceroute.md) | Traceroute — packet route with hop locations: System tracert (-d) with operator, AS, country and approximate location of every public hop (ipwho.is); route map in the HUB. Direct only: ICMP does not pass through a proxy or Tor. | direct |
<!-- /generated -->

See [Verify a photo](../how-to/verify-a-photo.md).

## What goes to LogVault

`verify.set` with the full card (grades, texts, verdict), stage `verification`. Every change of a card is a new entry, so the history of the assessment is kept.

## Methodological warnings

- Missing metadata is not proof of manipulation; most platforms strip EXIF. Present metadata is not proof of authenticity; it is easy to edit.
- Reverse image search finds earlier copies, not the original. The earliest copy found is only an upper bound for the creation date.
- Geolocation needs several independent features (skyline, road layout, signs), not one.
- Grade 1 requires independent confirmation. Two outlets repeating the same agency report are one source.
- Write down why you gave a grade. A bare "B2" cannot be reviewed.
- Keep `in progress` until the checks are done. A rejected item stays in the case; its rejection is a finding.

## Example from the tutorial

The tutorial grades the IANA page as A1: the operator of the root zone describing its own reserved domain, confirmed by the RDAP record. File: "HTML saved from the context menu; hash recorded". Verdict: `verified`.
