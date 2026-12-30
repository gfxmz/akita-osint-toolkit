# Narzędzia Runnera AKITA



Runner uruchamia wyłącznie narzędzia z listy dozwolonych (`engine/akita/tools.json`, własne w `%LOCALAPPDATA%\AKITA\narzedzia.json`). Zasady:



- bez powłoki: każda wartość jest osobnym argumentem procesu po walidacji wzorcem;

- narzędzia z repozytoriów git są instalowane na przypiętym commicie, każde we własnym venv (`%LOCALAPPDATA%\AKITA\narzedzia\<repo>-<commit12>`); zmiana commitu oznacza nowy katalog;

- każdy przebieg ma własny folder `%LOCALAPPDATA%\AKITA\przebiegi\<sprawa>\<id>`; wszystkie powstałe pliki (dane, logi, wejście) stają się dowodami SHA-256, a `_manifest.json` jest wiązany z wpisem LogVault (`result_sha`);

- sekrety leżą w Menedżerze poświadczeń Windows (`AKITA/<grupa>/<NAZWA>`), trafiają tylko do zmiennych środowiskowych procesu i nigdy do logu ani do HUB;

- stan narzędzia (np. plik sesji Telethon) leży w `narzedzia\_stan\<grupa>` i nie jest dowodem;

- `run` uruchamia na pierwszym planie (wyjście na żywo), `start` jako zadanie w tle, niezależne od przeglądarki i terminala; zadanie, którego proces zniknął, jest oznaczane jako błąd.



## Polecenia



```powershell

akita tool list

akita tool info <narzędzie>          # parametry, źródło, sekrety

akita tool install <narzędzie>       # git clone @ commit + venv + requirements

akita tool run <narzędzie> [wartość] -p nazwa=wartość ...

akita tool start <narzędzie> ...      # w tle

akita tool jobs | status <id> | cancel <id>

akita secret set <grupa> <NAZWA>      # pytanie bez echa

akita secret list | delete <grupa> <NAZWA>

akita tool login telegram-fetch       # jednorazowe logowanie → TG_SESSION_STRING

```



W HUB: zakładka Narzędzia (formularz z parametrami, instalacja, sekrety, zadania z podglądem na żywo, przerwanie).



## Narzędzia wbudowane



| ID | Co robi | Parametr |

|---|---|---|

| `dns` | rekordy A/AAAA | `host` |

| `rdap` | RDAP (następca WHOIS) przez rdap.org | `domena` |

| `crtsh` | subdomeny z Certificate Transparency (crt.sh) | `domena` |

| `headers` | nagłówki HTTP (HEAD) | `url` |

| `maigret`, `sherlock` | nazwa użytkownika w serwisach (po `pip install`) | `username` |



## Narzędzia z repozytoriów gfxmz



### nitter — `gfxmz/nitter-scraper` @ `b36f184d20f6`



Wpisy X/Twitter wg hashtagów przez instancje Nitter. Ścieżka HTTP, awaryjnie Selenium (wymaga Chrome). Wynik: CSV + JSONL z cechami pod NLP.



```powershell

akita tool install nitter

akita tool run nitter -p hashtagi="ukraine,poland" -p max=200 -p od=2026-12-01 -p silnik=requests

akita tool run nitter -p hashtagi=ukraine -p instancje="https://moja-instancja.example"

```



Publiczne instancje często odpowiadają HTTP 429 lub 403. Stan instancji można sprawdzić na <https://status.d420.de/>, a najlepiej podać własną instancję w parametrze `instancje`. Repozytorium nie ma pliku LICENSE (w README jest tylko plakietka MIT), więc warto go dodać.



### telegram-fetch, telegram-crawl, telegram-network — `gfxmz/telegram-scraper` @ `750fc6079c9d`



Wymagane jednorazowe przygotowanie:



```powershell

akita tool install telegram-fetch

akita secret set telegram API_ID          # z https://my.telegram.org

akita secret set telegram API_HASH

akita tool login telegram-fetch           # kod z Telegrama → wklej TG_SESSION_STRING

```



Użycie:



```powershell

akita tool start telegram-fetch -p kanaly="@kanal1,@kanal2" -p od=2026-01-01

akita tool start telegram-crawl -p ziarna="@kanal1" -p glebokosc=2 -p na_poziom=20

akita tool run telegram-network -p przebieg=<ID przebiegu telegram-crawl>

```



`telegram-network` działa offline na folderze przebiegu `telegram-crawl`; pliki, które tworzy (rankingi, graf HTML, eksport Gephi), są dołączane jako dowody. Sesja daje pełny dostęp do konta Telegram i dlatego jest przechowywana wyłącznie w Menedżerze poświadczeń.



### slr-oa, slr-metadata, slr-snowball — `gfxmz/slr-scripts` @ `d4da74c08a41`



```powershell

akita tool install slr-oa

akita tool run slr-oa -p csv=C:\dane\scopus.csv -p email=ja@example.org -p rok_od=2015 -p abstrakty=tak

akita tool run slr-metadata -p csv=C:\dane\doi.csv -p email=ja@example.org

akita tool run slr-snowball -p csv=C:\dane\korpus.csv -p email=ja@example.org -p kierunek=backward

akita secret set slr CORE_API_KEY         # opcjonalnie

```



`scihub-dl.py` nie jest zarejestrowany. Runner włącza tylko źródła Open Access, a to zgodnie z zasadą legalności z `ETYKA_I_PRAWO.md`.



## Wyniki testów (2026-12-29, Windows 11, Python 3.13)



| Przebieg | Wynik |

|---|---|

| `slr-metadata` na `examples/sample_scopus_export.csv` | exit 0, 3 pliki, 25 s |

| `slr-oa` na tym samym pliku | exit 0, 4/4 PDF, 0 brakujących, 8 plików, 74 s |

| `nitter` `#ukraine`, silnik `requests` | exit 2: publiczna instancja zwróciła HTTP 429, czyli ograniczenie po stronie instancji |

| `telegram-fetch` bez kluczy | odmowa przed startem: „Brak sekretu API_ID (grupa telegram)” |

| `crtsh` jako zadanie w tle spoza drzewa procesów | exit 0, zadanie przetrwało proces uruchamiający |



## Własne narzędzie



Dodaj wpis w `%LOCALAPPDATA%\AKITA\narzedzia.json` w tym samym formacie co `tools.json`. Rodzaje parametrów:



- `value`: pojedyncza wartość (`pattern` albo `choices`);

- `list`: wiele argumentów;

- `lines`: lista zapisywana do pliku, a w argumencie trafia ścieżka do niego;

- `file`: plik kopiowany do `_wejscie`; dostępny jako `{nazwa}` albo jako folder `{nazwa.dir}`;

- `flag`: wartość logiczna;

- `run`: ID wcześniejszego przebiegu.



Elementy `{"if": "param", "args": [...]}` są dodawane tylko wtedy, gdy parametr jest ustawiony.



## Wyniki jako tabela



Po zakończeniu zadania zakładka Narzędzia w HUB pokazuje pliki danych z folderu przebiegu (CSV/TSV, JSONL, JSON) jako tabelę:



- wybór pliku i filtrowanie wierszy;

- sortowanie po kliknięciu nagłówka (kolumny liczbowe sortują się liczbowo);

- klikalne linki, a dwuklik rozwija komórkę;

- eksport bieżącego widoku do CSV i przełącznik „Surowy log”.



Podgląd obejmuje do 1000 wierszy, a pełne dane zostają w pliku-dowodzie. W terminalu: `akita tool result <id> [--file plik] [-n 30]`.



## Izolacja i trasy ruchu



Każdy przebieg działa w Windows Job Object:



- domyślny limit to 4 GB pamięci i 64 aktywne procesy; narzędzie może je zmienić polem `"limits": {"memory_mb": ..., "max_processes": ...}` (narzędzia Telegrama mają 8 GB i 16 procesów);

- przekroczenie limitu czasu, przerwanie albo awaria Runnera kończą całe drzewo procesów naraz, łącznie z procesami potomnymi, np. Chrome uruchomionym przez Selenium;

- w `_manifest.json` i w LogVault zapisywane są limity oraz szczytowe zużycie pamięci (`sandbox.peak_memory_mb`).



Trasa ruchu jest wybierana przy każdym przebiegu: w HUB pole „trasa”, w CLI `--route`.



| Trasa | Działanie |

|---|---|

| `direct` | bez pośrednika |

| `proxy` | `routes.proxy` z `ustawienia.json`, przekazywane w `HTTP(S)_PROXY` i `ALL_PROXY` |

| `tor` | SOCKS5 Tora: najpierw `127.0.0.1:9050` (usługa), potem `9150` (Tor Browser), albo adres z `routes.tor`; nazwy domen rozwiązuje proxy |

| `none` | narzędzie offline; ruch kierowany na zamknięty port, żeby wyłapać przypadkowe połączenia |



Plik `%LOCALAPPDATA%\AKITA\ustawienia.json`:



```json

{

  "routes": {

    "tor": "socks5h://127.0.0.1:9150",

    "proxy": "http://127.0.0.1:8080"

  }

}

```



Każde narzędzie ma listę dozwolonych tras (`routes`):



- `dns` działa tylko `direct`, bo zapytania DNS ominęłyby proxy;

- `telegram-fetch` i `telegram-crawl` działają tylko `direct`, bo Telethon nie korzysta z proxy ze zmiennych środowiskowych;

- `telegram-network` działa tylko offline (`none`).



Przed startem AKITA sprawdza, czy proxy lub Tor odpowiada, a gdy nie, odmawia uruchomienia. W venv narzędzi z repozytoriów instalowany jest PySocks, dzięki któremu `requests` obsługuje adresy `socks5h://`.



Ograniczenie: trasa `none` nie jest zaporą sieciową. Twarde blokowanie ruchu przez reguły Windows Firewall jest planowane w KM3.

## Znaczniki czasu RFC 3161



- `akita stamp log`: znakuje głowę łańcucha LogVault, czyli potwierdza, że cały dotychczasowy rejestr istniał najpóźniej w tej chwili.

- `akita stamp file <ścieżka|SHA-256>`: znakuje plik lub dowód.

- `akita stamp list` wyświetla znaczniki, a `akita stamp verify` je weryfikuje.

- W HUB: zakładka LogVault, przyciski „Znacznik czasu RFC 3161” i „Weryfikuj znaczniki”.

- Domyślny serwer znaczników (TSA) to FreeTSA; do wyboru są też `--tsa digicert` i `--tsa sectigo`.

- Odpowiedź serwera (plik `.tsr`) jest dowodem, a w LogVault powstaje wpis `stamp`.

- Weryfikacja:

  - zawsze: status, skrót celu, nonce (ochrona przed ponownym użyciem starej odpowiedzi) i odczyt czasu;

  - kryptograficznie, czyli podpis TSA i łańcuch certyfikatów: przez OpenSSL (jest w Git for Windows) z certyfikatami CA pobieranymi do `%LOCALAPPDATA%\AKITA\tsa\`. Dla DigiCert i Sectigo certyfikaty nie są jeszcze skonfigurowane, więc ich znaczniki nie mają weryfikacji podpisu.

- Automatyczne znakowanie manifestu każdego przebiegu Runnera: `"tsa_auto": true` w `ustawienia.json`. Gdy serwer jest niedostępny, przebieg i tak się kończy, a błąd trafia do opisu zadania.



## IPScope i traceroute



`ipscope` przyjmuje trop: IPv4 lub IPv6, domenę, URL, e-mail albo `ASxxxx`, i składa z niego jeden raport.



| Trop | Źródła |

|---|---|

| IP | DNS PTR (DoH), RDAP, RIPEstat (prefiks, AS, abuse, GeoLite), Shodan InternetDB (porty, CVE), ipwho.is, Tor Onionoo, zakresy proxy Cloudflare, GreyNoise community; z kluczem AbuseIPDB i VirusTotal |

| domena / URL | DNS przez DoH (A, AAAA, CNAME, MX, NS, TXT, CAA, SOA, SPF, DMARC, identyfikatory weryfikacji z TXT), RDAP (dla subdomeny domena rejestrowana), crt.sh, a dla adresów IP domeny RIPEstat i Cloudflare |

| e-mail | DNS domeny (MX, SPF, DMARC), RDAP |

| AS | RDAP, RIPEstat (właściciel, ogłaszane prefiksy, abuse) |



- Wynik w `raport.json`:

  - `findings` to tabela ustaleń (źródło, pole, wartość) wyświetlana w HUB;

  - `relations` to lista powiązań pod graf (KM3);

  - zapisywane są też czasy i błędy poszczególnych źródeł.

- DNS idzie przez DoH, więc z trasą Tor nazwy nie wyciekają do lokalnego resolwera.

- Klucze są opcjonalne: `akita secret set ipscope ABUSEIPDB_KEY`, `VT_KEY` i `GREYNOISE_KEY`.

- `traceroute` to systemowy `tracert -d`, działający tylko bezpośrednio.

- Testy z 29.12.2026 (1.1.1.1, AS5617, onet.pl, www.wp.pl): wszystkie źródła odpowiadały oprócz crt.sh, które w tym czasie zwracało HTTP 502 albo przekraczało limit czasu. Taki błąd źródła jest zapisywany w raporcie i nie przerywa pozostałych.

## Narzędzia wbudowane (0.1-alpha.1)

Uruchamiane przez Runner jako `python -m akita.t <narzędzie> parametr=wartość`. Wynik `wynik.json`: pole `wyniki` (tabela w HUB), `relations` (graf sprawy), pozostałe proste pola (karty podsumowania).

| id | nazwa | grupa | parametry | trasy |
|---|---|---|---|---|
| `multisearch` | MultiSearch — 69 wyszukiwarek naraz | Ludzie i tożsamość | `fraza`, `grupa` (opc.), `wikipedia` (opc.) | direct, proxy, tor |
| `permutator` | Permutator — loginy i adresy e-mail z imienia i nazwiska | Ludzie i tożsamość | `imie`, `nazwisko`, `domeny` (opc.), `drugie` (opc.), `rok` (opc.) | none |
| `translit` | Translit — transliteracja nazw | Ludzie i tożsamość | `tekst` | none |
| `phonescope` | PhoneScope — numer telefonu | Ludzie i tożsamość | `numer`, `kraj` (opc.) | none |
| `mailscope` | MailScope — adres e-mail | Ludzie i tożsamość | `email` | direct, proxy, tor |
| `stamp` | Stamp — analiza nagłówków e-mail | Ludzie i tożsamość | `plik` | none |
| `bazar` | Bazar — ogłoszenia i serwisy aukcyjne | Ludzie i tożsamość | `fraza` | none |
| `linkscope` | LinkScope — łańcuch przekierowań i czas z identyfikatorów | Strony i domeny | `url`, `max_skokow` (opc.) | direct, proxy, tor |
| `timelab` | TimeLab — historia strony w archiwach | Strony i domeny | `url` | direct, proxy, tor |
| `safecheck` | SafeCheck — podróbki domeny (typosquatting) | Strony i domeny | `domena`, `limit` (opc.) | direct, proxy, tor |
| `patternlab` | PatternLab — identyfikatory w tekście lub pliku | Strony i domeny | `plik` (opc.), `tekst` (opc.) | none |
| `myip` | MyIP — adres widoczny w Internecie | Strony i domeny | — | direct, proxy, tor |
| `registrypl` | RegistryPL — Biała lista VAT i KRS | Firmy i finanse | `nip` (opc.), `regon` (opc.), `krs` (opc.) | direct, proxy, tor |
| `corpscope` | CorpScope — firmy na świecie (GLEIF, sankcje) | Firmy i finanse | `nazwa` (opc.), `lei` (opc.) | direct, proxy, tor |
| `chainlab` | ChainLab — adres kryptowalutowy | Firmy i finanse | `adres` | direct, proxy, tor |
| `geoconvert` | GeoConvert — przeliczanie współrzędnych | Geolokalizacja | `wspolrzedne` | direct, proxy, tor |
| `geoquery` | GeoQuery — obiekty w okolicy (Overpass) | Geolokalizacja | `wspolrzedne`, `tagi` (opc.), `promien` (opc.) | direct, proxy, tor |
| `gnomon` | Gnomon — Słońce, cień i Księżyc | Geolokalizacja | `wspolrzedne`, `czas` (opc.), `wysokosc_obiektu` (opc.) | direct, proxy, tor |
| `eter` | Eter — położenie sieci Wi‑Fi i stacji bazowych | Geolokalizacja | `bssid` (opc.), `mcc` (opc.), `mnc` (opc.), `lac` (opc.), `cid` (opc.) | direct, proxy, tor |
| `radar` | Radar — samoloty i zdarzenia w okolicy | Geolokalizacja | `wspolrzedne`, `promien_km` (opc.) | direct, proxy, tor |
| `spectrum` | Spectrum — do czego służy częstotliwość | Geolokalizacja | `czestotliwosc` | none |
| `guardian` | Guardian — służby i schronienie w okolicy | Geolokalizacja | `wspolrzedne`, `promien` (opc.) | direct, proxy, tor |
| `raylab` | RayLab — odległości, namiary i triangulacja | Geolokalizacja | `punkty` | none |
| `filelab` | FileLab — metadane i odcisk pliku | Media i weryfikacja | `plik` | none |
| `lenslab` | LensLab — odwrotne wyszukiwanie obrazu | Media i weryfikacja | `url` | none |
| `factlab` | FactLab — sprawdzenie w serwisach fact-checkingowych | Media i weryfikacja | `fraza` | none |
| `videolab` | VideoLab — metadane filmu (yt-dlp) | Media i weryfikacja | `url` | direct, proxy, tor |
| `report` | Raport sprawy (Markdown + HTML) | Sprawa | — | none |

Klucze opcjonalne: `OPENSANCTIONS_API_KEY` (CorpScope) — `akita secret set corpscope OPENSANCTIONS_API_KEY`.
VideoLab wymaga `python -m pip install yt-dlp` (przycisk „Zainstaluj” w HUB).
