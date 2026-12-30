# Licences

## Content

### AKITA

| part | licence |
|---|---|
| code (engine, HUB, tools, tests) | [GPL-3.0-only](https://www.gnu.org/licenses/gpl-3.0.html), see `LICENSE` |
| documentation (`docs/`) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| logos and icons (`assets/`) | part of the project; same terms as the code unless stated otherwise |

The documentation licence is separate from the code licence because CC BY-SA is designed for text and GPL for software (open decision 3 of the documentation plan).

### Data catalogues

- External services (`external.json`) and the module catalogue (`catalog.json`) come from C.A.T. 8.73.0 by the same author.
- The repository catalogue (`repos.json`) is built from [osintshifu/awesome-osint-repos](https://github.com/osintshifu/awesome-osint-repos) (MIT) and lists only repositories with open-source licences compatible with GPL-3.0; see [Repositories](../reference/repositories.md).
- Data returned by external services keeps the terms of those services (for example OpenStreetMap data under the ODbL, GLEIF data under CC0). Check them before publishing results.

<!-- generated:licenses -->
### Dependencies of AKITA

The engine core has no dependencies (ADR-007).

| component | version | licence | used for |
|---|---|---|---|
| `@codemirror/lang-markdown` | 6.3.4 | MIT | HUB runtime |
| `@codemirror/lang-yaml` | 6.1.2 | MIT | HUB runtime |
| `@codemirror/language` | 6.11.3 | MIT | HUB runtime |
| `@codemirror/state` | 6.5.2 | MIT | HUB runtime |
| `@codemirror/view` | 6.38.6 | MIT | HUB runtime |
| `@lezer/highlight` | 1.2.1 | MIT | HUB runtime |
| `codemirror` | 6.0.2 | MIT | HUB runtime |
| `leaflet` | 1.9.4 | BSD-2-Clause | HUB runtime |
| `@types/firefox-webext-browser` | 120.0.4 | MIT | HUB build and tests |
| `@types/leaflet` | 1.9.20 | MIT | HUB build and tests |
| `esbuild` | 0.25.10 | MIT | HUB build and tests |
| `jsdom` | 25.0.1 | MIT | HUB build and tests |
| `typescript` | 5.9.3 | Apache-2.0 | HUB build and tests |
| `textual` (Python) | 8.2.8 | see [PyPI](https://pypi.org/project/textual/) | optional TUI |

### External Runner tools

Installed on demand, each in its own venv; not shipped with AKITA.

| tool | package or repository | version | licence |
|---|---|---|---|
| [`dnstwist`](../reference/tools/dnstwist.md) | [dnstwist](https://pypi.org/project/dnstwist/) | 20250130 | Apache-2.0 |
| [`gallery-dl`](../reference/tools/gallery-dl.md) | [gallery-dl](https://pypi.org/project/gallery-dl/) | 1.32.23 | GPL-2.0 |
| [`holehe`](../reference/tools/holehe.md) | [holehe](https://pypi.org/project/holehe/) | 1.61 | GPL-3.0 |
| [`ignorant`](../reference/tools/ignorant.md) | [ignorant](https://pypi.org/project/ignorant/) | 1.2 | GPL-3.0 |
| [`linkook`](../reference/tools/linkook.md) | [linkook](https://pypi.org/project/linkook/) | 1.1.3 | MIT |
| [`maigret`](../reference/tools/maigret.md) | [maigret](https://pypi.org/project/maigret/) | 0.6.7 | MIT |
| [`markitdown`](../reference/tools/markitdown.md) | [markitdown](https://pypi.org/project/markitdown/) | 0.1.10 | MIT |
| [`nitter`](../reference/tools/nitter.md) | [gfxmz/nitter-scraper](https://github.com/gfxmz/nitter-scraper) | `b36f184d20f6` | see repository |
| [`onionsearch`](../reference/tools/onionsearch.md) | [onionsearch](https://pypi.org/project/onionsearch/) | 1.3 | GPL-3.0 |
| [`puncia`](../reference/tools/puncia.md) | [puncia](https://pypi.org/project/puncia/) | 0.42 | MIT |
| [`shadowfinder`](../reference/tools/shadowfinder.md) | [shadowfinder](https://pypi.org/project/shadowfinder/) | 0.7.1 | MIT |
| [`sherlock`](../reference/tools/sherlock.md) | [sherlock-project](https://pypi.org/project/sherlock-project/) | 0.16.2 | MIT |
| [`slr-metadata`](../reference/tools/slr-metadata.md) | [gfxmz/slr-scripts](https://github.com/gfxmz/slr-scripts) | `d4da74c08a41` | see repository |
| [`slr-oa`](../reference/tools/slr-oa.md) | [gfxmz/slr-scripts](https://github.com/gfxmz/slr-scripts) | `d4da74c08a41` | see repository |
| [`slr-snowball`](../reference/tools/slr-snowball.md) | [gfxmz/slr-scripts](https://github.com/gfxmz/slr-scripts) | `d4da74c08a41` | see repository |
| [`socialscan`](../reference/tools/socialscan.md) | [socialscan](https://pypi.org/project/socialscan/) | 2.0.1 | MPL-2.0 |
| [`socid`](../reference/tools/socid.md) | [socid-extractor](https://pypi.org/project/socid-extractor/) | 0.1.2 | GPL-3.0 |
| [`telegram-crawl`](../reference/tools/telegram-crawl.md) | [gfxmz/telegram-scraper](https://github.com/gfxmz/telegram-scraper) | `750fc6079c9d` | see repository |
| [`telegram-fetch`](../reference/tools/telegram-fetch.md) | [gfxmz/telegram-scraper](https://github.com/gfxmz/telegram-scraper) | `750fc6079c9d` | see repository |
| [`telegram-network`](../reference/tools/telegram-network.md) | [gfxmz/telegram-scraper](https://github.com/gfxmz/telegram-scraper) | `750fc6079c9d` | see repository |
| [`tg-phone`](../reference/tools/tg-phone.md) | [telegram-phone-number-checker](https://pypi.org/project/telegram-phone-number-checker/) | 1.2.2 | MIT |
| [`trafilatura`](../reference/tools/trafilatura.md) | [trafilatura](https://pypi.org/project/trafilatura/) | 2.4.0 | Apache-2.0 |
| [`user-scanner`](../reference/tools/user-scanner.md) | [user-scanner](https://pypi.org/project/user-scanner/) | 1.5.2.8 | MIT |
| [`waymore`](../reference/tools/waymore.md) | [waymore](https://pypi.org/project/waymore/) | 9.1 | MIT |
<!-- /generated -->

Licences of external tools are taken from `tools.json` at the time they were pinned; check the upstream repository for the current terms.
