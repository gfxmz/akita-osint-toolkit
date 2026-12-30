# AKITA Runner tools

The Runner starts only allow-listed tools (`engine/akita/tools.json`; your own tools go in `%LOCALAPPDATA%\AKITA\user_tools.json`). Rules:

- no shell: every value is a separate process argument after validation against a pattern;
- tools from git repositories are installed at a pinned commit, each in its own venv (`%LOCALAPPDATA%\AKITA\tools\<repo>-<commit12>`); a commit change means a new folder;
- every run has its own folder `%LOCALAPPDATA%\AKITA\runs\<case>\<id>`; all files produced (data, logs, input) become SHA-256 evidence, and `_manifest.json` is bound to the LogVault entry (`result_sha`);
- secrets live in the Windows Credential Manager (`AKITA/<group>/<NAME>`), are passed only to the process environment and never reach the log or the HUB;
- tool state (e.g. a Telethon session file) lives in `tools\_state\<group>` and is not evidence;
- `run` runs in the foreground (live output), `start` runs as a background job independent of the browser and terminal; a job whose process disappeared is marked as failed.

## Commands

```powershell
akita tool list
akita tool info <tool>               # parameters, source, secrets
akita tool install <tool>            # git clone @ commit + venv + requirements
akita tool run <tool> [value] -p name=value ...
akita tool start <tool> ...          # in the background
akita tool jobs | status <id> | cancel <id>
akita tool result <id> [--file file] [-n 30]
akita secret set <group> <NAME>      # prompt without echo
akita secret list | delete <group> <NAME>
akita tool login telegram-fetch      # one-time login → TG_SESSION_STRING
```

In the HUB: the Tools tab (parameter form, installation, secrets, jobs with live preview, cancellation, watches).

## Built-in tools (0.1-alpha.1)

Run by the Runner as `python -m akita.t <tool> parameter=value`. Output `result.json`: the `results` field (table in the HUB), `relations` (case graph, `{from, relation, to, source}`), other simple fields (summary cards). The table below is generated from `engine/akita/tools.json`.

| id | name | group | parameters | routes |
|---|---|---|---|---|
| `traceroute` | Traceroute — packet route with hop locations | Websites and domains | `host`, `max_hops` (opt.) | direct |
| `multisearch` | MultiSearch — 69 search engines at once | People and identity | `query`, `group` (opt.), `wikipedia` (opt.) | direct, proxy, tor |
| `permutator` | Permutator — usernames and e-mail addresses from a name | People and identity | `first_name`, `last_name`, `domains` (opt.), `middle_name` (opt.), `year` (opt.) | none |
| `translit` | Translit — name transliteration | People and identity | `text` | none |
| `phonescope` | PhoneScope — phone number | People and identity | `number`, `country_code` (opt.) | none |
| `mailscope` | MailScope — e-mail address | People and identity | `email` | direct, proxy, tor |
| `stamp` | Stamp — e-mail header analysis | People and identity | `file` | none |
| `bazar` | Bazar — classifieds and auction sites | People and identity | `query` | none |
| `linkscope` | LinkScope — redirect chain and time from identifiers | Websites and domains | `url`, `max_hops` (opt.) | direct, proxy, tor |
| `timelab` | TimeLab — page history in web archives | Websites and domains | `url` | direct, proxy, tor |
| `safecheck` | SafeCheck — lookalike domains (typosquatting) | Websites and domains | `domain`, `limit` (opt.) | direct, proxy, tor |
| `patternlab` | PatternLab — identifiers in text or a file | Websites and domains | `file` (opt.), `text` (opt.) | none |
| `myip` | MyIP — address visible on the Internet | Websites and domains | — | direct, proxy, tor |
| `registrypl` | RegistryPL — Polish VAT white list and KRS | Companies and finance | `nip` (opt.), `regon` (opt.), `krs` (opt.) | direct, proxy, tor |
| `corpscope` | CorpScope — companies worldwide (GLEIF, sanctions) | Companies and finance | `name` (opt.), `lei` (opt.) | direct, proxy, tor |
| `chainlab` | ChainLab — cryptocurrency address | Companies and finance | `address` | direct, proxy, tor |
| `geoconvert` | GeoConvert — coordinate conversion | Geolocation | `coords` | direct, proxy, tor |
| `geoquery` | GeoQuery — nearby objects (Overpass) | Geolocation | `coords`, `tags` (opt.), `radius` (opt.) | direct, proxy, tor |
| `gnomon` | Gnomon — Sun, shadow and Moon | Geolocation | `coords`, `time` (opt.), `object_height` (opt.) | direct, proxy, tor |
| `eter` | Eter — location of Wi‑Fi networks and cell towers | Geolocation | `bssid` (opt.), `mcc` (opt.), `mnc` (opt.), `lac` (opt.), `cid` (opt.) | direct, proxy, tor |
| `radar` | Radar — aircraft and events nearby | Geolocation | `coords`, `radius_km` (opt.) | direct, proxy, tor |
| `spectrum` | Spectrum — what a frequency is used for | Geolocation | `frequency` | none |
| `guardian` | Guardian — emergency services and shelter nearby | Geolocation | `coords`, `radius` (opt.) | direct, proxy, tor |
| `raylab` | RayLab — distances, bearings and triangulation | Geolocation | `points` | none |
| `filelab` | FileLab — file metadata and fingerprint | Media and verification | `file` | none |
| `lenslab` | LensLab — reverse image search | Media and verification | `url` | none |
| `factlab` | FactLab — fact-checking services | Media and verification | `query` | none |
| `report` | Case report (Markdown + HTML) | Case | — | none |
| `ais` | AIS — ships nearby | Geolocation | `coords`, `radius_km` (opt.), `seconds` (opt.) | direct |

Small network helpers: `dns` (A/AAAA records, `host`, direct only), `rdap` (RDAP via rdap.org, `domain`), `crtsh` (subdomains from Certificate Transparency, `domain`), `headers` (HTTP HEAD, `url`).

Optional keys: `OPENSANCTIONS_API_KEY` (CorpScope) — `akita secret set corpscope OPENSANCTIONS_API_KEY`. VideoLab requires `python -m pip install yt-dlp` (the "Install" button in the HUB).

## Tools from the gfxmz repositories

### nitter — `gfxmz/nitter-scraper` @ `b36f184d20f6`

X/Twitter posts by hashtag through Nitter instances. HTTP path, Selenium fallback (requires Chrome). Output: CSV + JSONL with NLP features.

```powershell
akita tool install nitter
akita tool run nitter -p hashtags="ukraine,poland" -p max=200 -p since=2026-12-01 -p driver=requests
akita tool run nitter -p hashtags=ukraine -p instances="https://my-instance.example"
```

Public instances often answer HTTP 429 or 403. Instance status: <https://status.d420.de/>; ideally pass your own instance in `instances`.

### telegram-fetch, telegram-crawl, telegram-network — `gfxmz/telegram-scraper` @ `750fc6079c9d`

One-time setup:

```powershell
akita tool install telegram-fetch
akita secret set telegram API_ID          # from https://my.telegram.org
akita secret set telegram API_HASH
akita tool login telegram-fetch           # code from Telegram → paste TG_SESSION_STRING
```

Usage:

```powershell
akita tool start telegram-fetch -p channels="@channel1,@channel2" -p since=2026-01-01
akita tool start telegram-crawl -p seeds="@channel1" -p depth=2 -p per_level=20
akita tool run telegram-network -p run=<telegram-crawl run ID>
```

`telegram-network` works offline on a `telegram-crawl` run folder; the files it creates (rankings, HTML graph, Gephi export) are attached as evidence. The session gives full access to the Telegram account, so it is stored only in the Credential Manager.

### slr-oa, slr-metadata, slr-snowball — `gfxmz/slr-scripts` @ `d4da74c08a41`

```powershell
akita tool install slr-oa
akita tool run slr-oa -p csv=C:\data\scopus.csv -p email=me@example.org -p year_from=2015 -p abstracts=yes
akita tool run slr-metadata -p csv=C:\data\doi.csv -p email=me@example.org
akita tool run slr-snowball -p csv=C:\data\corpus.csv -p email=me@example.org -p direction=backward
akita secret set slr CORE_API_KEY         # optional
```

`scihub-dl.py` is deliberately not registered: the Runner enables only Open Access sources, in line with the legality principle.

## Test results (2026-12-29, Windows 11, Python 3.13)

| Run | Result |
|---|---|
| `slr-metadata` on `examples/sample_scopus_export.csv` | exit 0, 3 files, 25 s |
| `slr-oa` on the same file | exit 0, 4/4 PDFs, 0 missing, 8 files, 74 s |
| `nitter` `#ukraine`, driver `requests` | exit 2: the public instance returned HTTP 429 (rate limit on the instance side) |
| `telegram-fetch` without keys | refused before start: missing secret API_ID (group telegram) |
| `crtsh` as a background job outside the process tree | exit 0, the job survived the launching process |

## Custom tools

Add an entry to `%LOCALAPPDATA%\AKITA\user_tools.json` in the same format as `tools.json`. Parameter kinds:

- `value`: a single value (`pattern` or `choices`);
- `list`: several arguments;
- `lines`: a list written to a file; the argument receives the file path;
- `file`: a file copied to `_input`; available as `{name}` or as the folder `{name.dir}`;
- `flag`: a boolean;
- `run`: the ID of an earlier run.

Elements `{"if": "param", "args": [...]}` are added only when the parameter is set.

## Results as a table

When a job finishes, the Tools tab in the HUB shows the data files from the run folder (CSV/TSV, JSONL, JSON) as a table:

- file selection and row filtering;
- sorting by clicking a header (numeric columns sort numerically);
- clickable links; double-click expands a cell;
- export of the current view to CSV and a "Raw log" switch;
- a "Map" button when the table has coordinates (`coordinates` column, or `lat`/`lon`); Traceroute hops are joined in order.

The preview covers up to 1000 rows; full data stays in the evidence file.

## Isolation and traffic routes

Every run executes in a Windows Job Object:

- the default limit is 4 GB of memory and 64 active processes; a tool can change it with `"limits": {"memory_mb": ..., "max_processes": ...}` (Telegram tools have 8 GB and 16 processes);
- a timeout, cancellation or a Runner crash ends the whole process tree at once, including child processes such as Chrome started by Selenium;
- the limits and peak memory use (`sandbox.peak_memory_mb`) are recorded in `_manifest.json` and LogVault.

The route is chosen for every run: the "route" field in the HUB, `--route` in the CLI.

| Route | Behaviour |
|---|---|
| `direct` | no intermediary |
| `proxy` | `routes.proxy` from `settings.json`, passed in `HTTP(S)_PROXY` and `ALL_PROXY` |
| `tor` | Tor SOCKS5: first `127.0.0.1:9050` (service), then `9150` (Tor Browser), or the address from `routes.tor`; host names are resolved by the proxy |
| `none` | offline tool; traffic is pointed at a closed port to catch accidental connections |

File `%LOCALAPPDATA%\AKITA\settings.json`:

```json
{
  "routes": {
    "tor": "socks5h://127.0.0.1:9150",
    "proxy": "http://127.0.0.1:8080"
  },
  "tsa_auto": false
}
```

Every tool has a list of allowed routes (`routes`):

- `dns` runs only `direct`, because DNS queries would bypass the proxy;
- `telegram-fetch` and `telegram-crawl` run only `direct`, because Telethon does not use proxies from environment variables;
- `telegram-network` runs only offline (`none`).

Before starting, AKITA checks that the proxy or Tor answers and refuses to run otherwise. PySocks is installed in the venvs of repository tools so that `requests` supports `socks5h://` addresses.

Limitation: the `none` route is not a firewall. Hard blocking through Windows Firewall rules is planned.

## RFC 3161 timestamps

- `akita stamp log`: timestamps the head of the LogVault chain, i.e. proves that the whole register existed no later than that moment.
- `akita stamp file <path|SHA-256>`: timestamps a file or a piece of evidence.
- `akita stamp list` shows timestamps, `akita stamp verify` verifies them.
- In the HUB: the LogVault tab, buttons "RFC 3161 timestamp" and "Verify timestamps".
- The default timestamp authority (TSA) is FreeTSA; `--tsa digicert` and `--tsa sectigo` are also available.
- The server response (`.tsr` file) is evidence, and a `stamp` entry is written to LogVault.
- Verification:
  - always: status, target hash, nonce (protection against replaying an old response) and the time;
  - cryptographically (TSA signature and certificate chain): through OpenSSL (shipped with Git for Windows) with CA certificates downloaded to `%LOCALAPPDATA%\AKITA\tsa\`. Certificates for DigiCert and Sectigo are not configured yet, so their timestamps have no signature verification.
- Automatic timestamping of every Runner run manifest: `"tsa_auto": true` in `settings.json`. When the server is unavailable the run still finishes and the error is added to the job description.

## IPScope and traceroute

`ipscope` takes a lead (`target`): IPv4 or IPv6, a domain, URL, e-mail or `ASxxxx`, and builds one report from it.

| Lead | Sources |
|---|---|
| IP | DNS PTR (DoH), RDAP, RIPEstat (prefix, AS, abuse, GeoLite), Shodan InternetDB (ports, CVE), ipwho.is, Tor Onionoo, Cloudflare proxy ranges, GreyNoise community; with a key AbuseIPDB and VirusTotal |
| domain / URL | DNS via DoH (A, AAAA, CNAME, MX, NS, TXT, CAA, SOA, SPF, DMARC, verification IDs from TXT), RDAP (the registered domain for a subdomain), crt.sh, and RIPEstat and Cloudflare for the domain's IP addresses |
| e-mail | domain DNS (MX, SPF, DMARC), RDAP |
| AS | RDAP, RIPEstat (holder, announced prefixes, abuse) |

- Output in `report.json`:
  - `findings` is the findings table (`source`, `field`, `value`) shown in the HUB;
  - `relations` is the list of relations for the graph;
  - `summary` holds target, type, sources, errors, sections, timing and per-source errors.
- DNS goes through DoH, so with the Tor route names do not leak to the local resolver.
- Keys are optional: `akita secret set ipscope ABUSEIPDB_KEY`, `VT_KEY` and `GREYNOISE_KEY`.
- `traceroute` is the system `tracert -d`, direct only. Columns: hop, IP, time [ms], AS, operator, country, city, coordinates, notes.
- Tests on 2026-12-29 (1.1.1.1, AS5617, onet.pl, www.wp.pl): all sources answered except crt.sh, which returned HTTP 502 or timed out at the time. Such a source error is recorded in the report and does not stop the others.
