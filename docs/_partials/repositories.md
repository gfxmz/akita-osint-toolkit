# Integration with awesome-osint-repos

Source: [osintshifu/awesome-osint-repos](https://github.com/osintshifu/awesome-osint-repos) (an MIT-licensed list; snapshot from 2026-12-28, 485 repositories). Thanks to the authors of the list and of all the tools.

## Selection rules

1. Only open-source licences compatible with AKITA's GPL-3.0 (MIT, BSD, Apache-2.0, MPL-2.0, GPL/AGPL/LGPL, EUPL, Unlicense). Excluded: 59 repositories without a licence (by default "all rights reserved") and 1 under CC-BY-SA-4.0 (a licence for content, not code).
2. Engine integration only for tools released on PyPI, working without a GUI, with deterministic output (JSON/CSV/TXT) and without paid API keys.
3. Every tool is installed in its own venv with a pinned version (`akita tool install <id>`); the version is checked after installation; each run is written to the case journal with SHA-256 hashes of the results.

## Integrated tools (0.1-alpha.1)

| id | tool | licence | input |
|---|---|---|---|
| holehe | megadose/holehe 1.61 | GPL-3.0 | e-mail |
| socialscan | iojw/socialscan 2.0.1 | MPL-2.0 | e-mail / login |
| ignorant | megadose/ignorant 1.2 | GPL-3.0 | phone |
| user-scanner | kaifcodec/user-scanner 1.5.2.8 | MIT | login |
| linkook | JackJuly/linkook 1.1.3 | MIT | login |
| socid | soxoj/socid-extractor 0.1.2 | GPL-3.0 | profile URL |
| dnstwist | elceef/dnstwist 20250130 | Apache-2.0 | domain |
| puncia | ARPSyndicate/puncia 0.42 | MIT | domain |
| waymore | xnl-h4ck3r/waymore 9.1 | MIT | domain |
| trafilatura | adbar/trafilatura 2.4.0 | Apache-2.0 | URL |
| markitdown | microsoft/markitdown 0.1.10 | MIT | file |
| gallery-dl | mikf/gallery-dl 1.32.23 | GPL-2.0 | URL |
| shadowfinder | bellingcat/ShadowFinder 0.7.1 | MIT | shadow, time |
| onionsearch | megadose/OnionSearch 1.3 | GPL-3.0 | query (Tor only) |
| tg-phone | bellingcat/telegram-phone-number-checker 1.2.2 | MIT | phone (telegram secrets) |

In addition, Maigret 0.6.7 and Sherlock 0.16.2 were moved from the global `pip` to pinned venvs.

## Catalog in the HUB

The "Repositories" tab shows 425 open-source repositories grouped by category, with licence, star count, input type and a marker for tools already available in AKITA. Refresh the catalog with `python tools/gen_repos.py <path to osint-repositories.csv>`.

## Rejected despite the licence

Tools requiring paid keys, a GUI browser or administrator rights, and frameworks duplicating AKITA features (SpiderFoot, Recon-ng): they are in the catalog but not integrated in the engine.
