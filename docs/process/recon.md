# Stage 1 — Reconnaissance

Search for and monitor information that may answer the research questions.

## Purpose (Berkeley Protocol)

The Protocol calls this phase "online inquiries": searching and monitoring online sources in a planned and documented way ([Berkeley Protocol, ch. VI, section A, p. 56](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). Reconnaissance produces leads and findings, not evidence. What to keep is decided in [triage](triage.md).

## In the HUB

- **Ctrl+K palette.** Paste a lead (e-mail, domain, login, phone, URL, IP, coordinates, Polish NIP, file hash). AKITA detects the type and suggests tools with ready parameters. Run one, add it to the Board as a task, send the lead to triage or pin it.
- **Stage 1 Reconnaissance.** The tool list at the top of the stage, in the suggested order of use.
- **Tools tab.** All tools with forms; **Sources** tab: [external services](../reference/services.md) and [repositories](../reference/repositories.md).
- **Board.** Tasks with a tool run in the background. A finished run moves its task to Established; a failed run moves it back to To do.

## In the CLI

```
akita suggest example.com              # detect the lead type, list tools
akita suggest example.com --run 1      # run the first suggestion as a background task
akita suggest jan@example.com --task   # add all suggestions as tasks
akita task add "Registration data" --tool rdap -p domain=example.com
akita task run t-1a2b3c
akita tool start crtsh -p domain=example.com
akita tool jobs
akita sources "reverse image"          # service catalog
akita board
```

## Tools for this stage

<!-- generated:stage-tools -->
Tools shown at the top of the stage in the HUB, in the suggested order of use (generated from `process.ts`).

| tool | what it does | routes |
|---|---|---|
| [`multisearch`](../reference/tools/multisearch.md) | MultiSearch — 69 search engines at once: Links to 69 search engines from the C.A.T. catalogue (general, social, code, documents, archives) plus Wikipedia suggestions. | direct, proxy, tor |
| [`maigret`](../reference/tools/maigret.md) | Maigret — username across services | direct |
| [`sherlock`](../reference/tools/sherlock.md) | Sherlock — username across services | direct |
| [`user-scanner`](../reference/tools/user-scanner.md) | User-scanner — username/e-mail on ~100 services: Checks username availability grouped by service category. Source: awesome-osint-repos (MIT licence). | direct |
| [`linkook`](../reference/tools/linkook.md) | Linkook — linked accounts (graph): Finds accounts and follows links between profiles to discover further identities. Source: awesome-osint-repos (MIT licence). | direct |
| [`holehe`](../reference/tools/holehe.md) | Holehe — e-mail registered on services: Checks 120+ services (password reset/sign-up) without notifying the owner. CSV output in the job folder. Source: awesome-osint-repos (GPL-3.0 licence). | direct |
| [`socialscan`](../reference/tools/socialscan.md) | Socialscan — e-mail/username availability: Quick check whether an e-mail or username is taken on popular services. Source: awesome-osint-repos (MPL-2.0 licence). | direct |
| [`ignorant`](../reference/tools/ignorant.md) | Ignorant — phone number on services: Checks whether a number is linked to accounts (Amazon, Instagram, Snapchat). Source: awesome-osint-repos (GPL-3.0 licence). | direct |
| [`phonescope`](../reference/tools/phonescope.md) | PhoneScope — phone number: E.164 formats, country, number type (PL ranges), links to lookup services and messengers. | none |
| [`mailscope`](../reference/tools/mailscope.md) | MailScope — e-mail address: MX/SPF/DMARC over DoH, provider and disposable-domain detection, Gravatar, links to breach checkers and search engines. | direct, proxy, tor |
| [`permutator`](../reference/tools/permutator.md) | Permutator — usernames and e-mail addresses from a name: Username and e-mail variants (diacritics, initials, year) to check in Maigret/Sherlock. | none |
| [`translit`](../reference/tools/translit.md) | Translit — name transliteration: Cyrillic ↔ Latin: ISO 9, BGN/PCGN, Polish, German and passport transcription — for finding surname variants; also repairs mojibake. | none |
| [`dns`](../reference/tools/dns.md) | DNS (A/AAAA) | direct |
| [`rdap`](../reference/tools/rdap.md) | RDAP (WHOIS successor) | direct |
| [`crtsh`](../reference/tools/crtsh.md) | Certificate Transparency (crt.sh) — subdomains | direct |
| [`puncia`](../reference/tools/puncia.md) | Puncia — subdomains (Subdomain Center): Passive subdomain enumeration from Subdomain Center / Exploit Observer. Source: awesome-osint-repos (MIT licence). | direct |
| [`dnstwist`](../reference/tools/dnstwist.md) | dnstwist — lookalike domains (phishing): Generates domain permutations (typosquatting, homoglyphs) and checks which are registered. Source: awesome-osint-repos (Apache-2.0 licence). | direct |
| [`ipscope`](../reference/tools/ipscope.md) | IPScope — report from a lead (IP, domain, URL, e-mail, AS): DNS over DoH, RDAP, RIPEstat (prefix, AS, abuse, GeoLite), Shodan InternetDB, ipwho.is, Tor Onionoo, crt.sh, Cloudflare ranges; with keys: AbuseIPDB, VirusTotal, GreyNoise. Output: findings table and a list of relations for the graph. | direct, proxy, tor |
| [`registrypl`](../reference/tools/registrypl.md) | RegistryPL — Polish VAT white list and KRS: VAT taxpayer register (status, bank accounts, representatives) and the current KRS extract (board, shareholders, capital); relations for the case graph. | direct, proxy, tor |
| [`corpscope`](../reference/tools/corpscope.md) | CorpScope — companies worldwide (GLEIF, sanctions): GLEIF search (LEI, parent companies), optionally OpenSanctions (key), links to OpenCorporates, ICIJ, Companies House and sanctions lists. | direct, proxy, tor |
| [`geoquery`](../reference/tools/geoquery.md) | GeoQuery — nearby objects (Overpass): OpenStreetMap objects by tag within a radius of a point, sorted by distance. | direct, proxy, tor |
| [`eter`](../reference/tools/eter.md) | Eter — location of Wi‑Fi networks and cell towers: Geolocates a BSSID or GSM/LTE cell with BeaconDB, network card vendor (OUI) and links to WiGLE, BTSearch, CellMapper. | direct, proxy, tor |
| [`radar`](../reference/tools/radar.md) | Radar — aircraft and events nearby: Aircraft from OpenSky within a radius, earthquakes from USGS and links to ADS-B Exchange, MarineTraffic, NASA FIRMS, Blitzortung. | direct, proxy, tor |
| [`ais`](../reference/tools/ais.md) | AIS — ships nearby: Ships from AIS: name, MMSI, IMO, flag (flags of convenience marked), type, speed, course, destination; map in the HUB. Without a key: Digitraffic (Finnish waters); with AISSTREAM_KEY (free, aisstream.io): live worldwide. | direct |
| [`spectrum`](../reference/tools/spectrum.md) | Spectrum — what a frequency is used for: Radio band allocation table (offline): broadcasting, aviation, public services, GNSS, ISM, cellular, Wi‑Fi, drones. | none |
| [`onionsearch`](../reference/tools/onionsearch.md) | OnionSearch — .onion search engines: Queries a dozen .onion search engines. Requires a local Tor (127.0.0.1:9050). Source: awesome-osint-repos (GPL-3.0 licence). | tor |
| [`nitter`](../reference/tools/nitter.md) | Nitter — X/Twitter posts by hashtag: gfxmz/nitter-scraper: fast HTTP path with a Selenium (Chrome) fallback. Output CSV + JSONL with NLP-ready features. Check healthy instances: https://status.d420.de/ | direct, proxy, tor |
| [`telegram-crawl`](../reference/tools/telegram-crawl.md) | Telegram — snowball crawl of a channel network: gfxmz/telegram-scraper crawl.py: seeds → mentioned/forwarded channels → … Output feeds network analysis (telegram-network). Route: direct only (Telethon does not use proxies from environment variables). | direct |
| [`tg-phone`](../reference/tools/tg-phone.md) | Telegram — does a number have an account: Bellingcat: checks whether a number is linked to a Telegram account (id, username). Source: awesome-osint-repos (MIT licence). | direct |
| [`bazar`](../reference/tools/bazar.md) | Bazar — classifieds and auction sites: Search links for 21 classifieds sites in PL/EU/RU/UA, sorted newest first. | none |
<!-- /generated -->

Lookups are visible to their targets in different ways; see the route column and [Use Tor or a proxy](../how-to/use-tor-or-proxy.md).

## What goes to LogVault

- every tool run: `tool.run` with parameters, argv, route, exit code and the hash of the run manifest; stage `collection` (the run creates material);
- every task added, moved or run, with stage `recon`;
- pins and Ctrl+K actions taken on the Board.

Searches made directly in the browser outside AKITA are not logged. Record important ones in the journal (`akita note add "searched X in Y, 0 results"`), because negative results are findings too.

## Methodological warnings

- A username match on another platform is a lead, not an identification. Name collisions are common.
- Tool coverage changes without notice: a site that returns nothing today may have blocked the tool.
- Keep to the plan scope. Leads outside it go to the journal or to a new case, not into this one.
- Choose the network route consciously ([Use Tor or a proxy](../how-to/use-tor-or-proxy.md)): some lookups are visible to the target (DNS of their own server, page visits, e-mail checks against login forms).
- Account and e-mail checks touch personal data. Read [Ethics and law](../explanation/ethics-and-law.md) before profiling a person.

## Example from the tutorial

`akita suggest example.com` proposes `dns`, `rdap`, `crtsh` and others; the tutorial runs `rdap` as a task and moves on to triage with the registration record.
