# AKITA — plan główny

AKITA — Advanced Kit for Intelligence & Threat Analysis. Następca C.A.T. v8.73.0 (Brave), który pozostaje osobnym, zamrożonym projektem referencyjnym (poza tym repozytorium). Decyzje architektoniczne: `docs/adr/`.

## Kształt systemu

```
LibreWolf: rozszerzenia AKITA (7 grup, TypeScript)  ──native messaging──┐
                                                                         ▼
                    AKITA Engine (Python, lokalny): sprawa, dowody, LogVault,
                    notatki .md, rejestr narzędzi (Runner), wtyczki źródeł
                                                                         ▲
              akita (CLI) · akita shell · akita tui (później) ───────────┘
```

## Kamienie milowe

| KM | Zakres | Status |
|---|---|---|
| KM1a | Rdzeń silnika: sprawy, magazyn dowodów, LogVault (łańcuch SHA-256), notatki .md, CLI `akita`, testy | W TOKU |
| KM1b | Host native messaging + rejestracja dla LibreWolf (Windows); `akita shell` | TODO |
| KM1c | Szkielet rozszerzeń (TypeScript, esbuild, XPI, `web-ext lint`); grupa Rdzeń: HUB z konsolą, CaseLab, LogVault, ReportLab, Notatnik | TODO |
| KM1d | Runner: rejestr narzędzi, venv, Job Object, trasa (bezpośrednio/proxy/Tor); Maigret + jeden scraper użytkownika | TODO |
| KM1e | Wzorcowe przeniesienie modułu API (IPScope) do silnika + interfejs w rozszerzeniu | TODO |
| KM1f | Instalator Windows, CI (Windows runner), wydanie 0.1-alpha | TODO |
| KM2 | Przeniesienie pozostałych modułów do grup (GEOINT, Sieć, Tożsamość, Podmioty, Media, Strona WWW) | TODO |
| KM3 | Moduły do przepisania: PageCapture, TimeLab, TabLab, Grimoire, Personas (kontenery + profile) | TODO |
| KM4 | Warstwa analityczna: HypoLab (ACH), IncidentLab (DISARM/STIX), szablon raportu, playbooki | TODO |
| KM5 | WIEDZA i treści; nota o pochodzeniu z C.A.T. z uzasadnieniem zmian | TODO |
| KM6 | Nowe źródła z rozdziału 7; Teleskop | TODO |
| KM7 | Linux, potem macOS; i18n; wydanie 1.0 | TODO |

## Zasady

- Silnik jest jedynym źródłem prawdy o sprawie, dowodach, notatkach i rejestrze czynności.
- Każda czynność dowodowa trafia do LogVault razem z narzędziem, wersją, parametrami i skrótem wyniku.
- Brak otwartych portów sieciowych i brak telemetrii; sieć wyłącznie na żądanie użytkownika.
- Runner wykonuje tylko narzędzia z rejestru, z parametrami sprawdzanymi według schematu, nigdy surowy tekst w powłoce.
- Nowy kod TypeScript ma tryb `strict`; stary JS przechodzi przez `checkJs` i jest przepisywany przy zmianach.
- Minimalne zależności, zablokowane wersje, SBOM, podpisane tagi.

## Wersje robocze (numeracja 9.0.0-alpha/beta, kontynuacja C.A.T.; od 2026-12-30 zastąpiona przez AKITA 0.1-alpha.1)

### Stan na 2026-12-29 — 9.0.0-alpha.1

- KM1a silnik + CLI — zrobione
- KM1b host native messaging (HKCU: LibreWolf + Mozilla), akita shell — zrobione
- KM1c AKITA HUB (Sprawa, Dowody, LogVault, Notatnik, Narzędzia, Konsola, menu kontekstowe) — zrobione w JS; migracja do TypeScript + esbuild, xterm.js i CodeMirror 6 w KM2
- KM1d Runner (lista dozwolonych, bez powłoki, limit czasu, wynik = dowód + LogVault) — zrobione; brak Job Object, routingu Tor i przypiętych venv (KM2); repozytoria scraperów użytkownika do dopisania w narzedzia.json
- KM1e IPScope › silnik — przesunięte do KM2 (wbudowane: dns, rdap, crtsh, headers)
- KM1f install.ps1, CI (testy + XPI jako artefakt), tag v9.0.0-alpha.1 — zrobione


### Stan na 2026-12-29 — 9.0.0-alpha.3

- KM2.1 HUB w TypeScript (strict, noUncheckedIndexedAccess), typowany protokół RPC (types.ts), esbuild, zależności przypięte w package-lock.json (npm zamiast pnpm — brak pnpm na stanowisku; zamiana w KM2.x) — zrobione
- KM2.3 Runner: Windows Job Object (limity pamięci/procesów, zabijanie drzewa), watchdog limitu czasu, trasy direct/proxy/tor/none z kontrolą dostępności, SOCKS5 z DNS po stronie proxy dla narzędzi wbudowanych, PySocks w venv — zrobione
- Następne: KM2.2 xterm.js + CodeMirror 6, KM2.4 IPScope › silnik, KM2.5 RFC 3161


### Stan na 2026-12-29 — 9.0.0-alpha.4

- Katalog modułów C.A.T. jako ekran startowy HUB (47 pozycji: gotowe 4, częściowo 7, plan 34, poza 2), generator tools/gen_catalog.py — zrobione
- KM2.5 RFC 3161: żądanie DER bez zależności, nonce, weryfikacja OpenSSL, znakowanie głowy LogVault / plików / manifestów (tsa_auto) — zrobione
- Następne: KM2.4 IPScope → silnik, KM2.2 xterm.js + CodeMirror 6, potem KM3 (moduły grupy ludzie/www/firmy)

### Stan na 2026-12-29 — 9.0.0-alpha.5

- Wygląd HUB w odcieniach szarości; ikona akita_angry_simple_black, logo akita_angry_full_black (assets/) — zrobione
- KM2.4 IPScope w silniku (akita.ipscope: 9 źródeł bez kluczy + 3 z kluczem, findings + relations) oraz traceroute — zrobione; graf powiązań i mapa w KM3
- Następne: KM2.2 xterm.js + CodeMirror 6, potem KM3 grupa „ludzie” (MultiSearch, PerMutator, Transliterator, PhoneScope, MailScope, Stamp)

### Stan na 2026-12-30 — 9.0.0-beta.1 (pierwsza kompletna wersja)

- KM3 w całości: 28 narzędzi wbudowanych w pakiecie akita.t (ludzie, strony, firmy, geo, media, raport), wszystkie zarejestrowane w tools.json i sprawdzone na żywych danych — zrobione
- Graf powiązań sprawy (case.graph z pól relations, układ siłowy SVG w HUB) i raport sprawy MD + HTML — zrobione
- Zakładki Serwisy (219 serwisów z 15_CAT_EXTERNAL) i Przeglądarka (TabLab, Crumbs, kontenery zamiast Personas) — zrobione
- Katalog modułów: gotowe 31, częściowo 11, plan 3 (Meridian, Fonoskop, ...), poza 3 (Bastion, Grimoire, Deinstaller)
- Poprawka: API Białej listy VAT przeniesione 15.10.2026 na wykazpodatnikowvat.mf.gov.pl/api (stary adres wygaszony)
- Testy: 52 (w tym 20 offline dla narzędzi wbudowanych); web-ext lint 0/0/0
- Następne (KM4): mapa (Radar, Traceroute, GeoQuery), obserwacja ogłoszeń w Bazarze, panel PageLab na stronie, xterm.js + CodeMirror 6; potem KM5: treści, nota o pochodzeniu C.A.T., Linux i macOS
### Stan na 2026-12-30 — 9.0.0-beta.2

- KM4 mapa: Leaflet 1.9.4 w paczce rozszerzenia (bez CDN), podkład CARTO Dark Matter, punkty i trasa (Traceroute) — zrobione
- Traceroute w silniku: skoki z AS, operatorem, krajem i współrzędnymi (ipwho.is), relacje między skokami — zrobione
- Obserwacje (alarms + notifications): ponowne uruchamianie narzędzia, różnica wierszy, wpis w dzienniku sprawy — zrobione
- Menu „analizuj zaznaczenie” i „prześledź link” — zrobione
- Bazar: OLX zwraca HTTP 403 dla zapytań spoza przeglądarki; obserwacja ogłoszeń wymaga skryptu w karcie (KM4.x)
- Następne: PageLab (panel na stronie), statki AIS w Radarze, xterm.js + CodeMirror 6, potem KM5 (treści, nota o C.A.T., Linux/macOS)

### Stan na 2026-12-30 — 9.0.0-beta.3

- Testy: 54 jednostkowe (silnik), PageLab w jsdom, E2E 29/29 narzędzi przez Runner, graf 400 węzłów / 470 krawędzi, LogVault i dowody spójne
- Poprawki po E2E: GLEIF z wyszukiwaniem pełnotekstowym (dawne nazwy), limit rachunków w grafie, Traceroute wykrywa anycast/CDN (RTT a odległość)
- KM4 PageLab: analiza strony z menu kontekstowego, pivoty po identyfikatorach śledzących, zakładka Strona — zrobione
- Następne: statki AIS w Radarze, xterm.js + CodeMirror 6, potem KM5

### Stan na 2026-12-30 — 9.0.0-beta.4

- AIS (KM4): Digitraffic bez klucza (wody fińskie), aisstream.io z kluczem (własny klient WebSocket na bibliotece standardowej), bandera z MMSI i oznaczenie tanich bander, typ statku — zrobione
- Klient HTTP narzędzi obsługuje odpowiedzi gzip
- Notatnik na CodeMirror 6 (motyw szary, wikilinki, Ctrl+S, Ctrl+F) — zrobione; xterm.js pominięty: konsola wykonuje polecenia silnika, nie powłokę z PTY, więc terminal nie daje tu realnej korzyści
- Następne: KM5 — treści (nota o pochodzeniu C.A.T. i uzasadnienie zmian), dokumentacja użytkownika, przygotowanie repozytorium GitHub; potem Linux i macOS

## AKITA 0.1-alpha.1 (2026-12-30)

Pierwsza wersja pod własną numeracją. Wersje robocze 9.0.0-alpha.1 do 9.0.0-beta.6 (numeracja kontynuująca C.A.T. v8.73) są historią rozwoju tej wersji.

- Interfejs według procesu dochodzenia (Protokół z Berkeley): strona główna Moduły C.A.T., etapy 0–7 w górnym pasku z narzędziami etapu, Tablica, ocena wstępna, karty weryfikacji, paleta Ctrl+K
- AKITA CLI z parytetem HUB i tryb pełnoekranowy `akita tui`
- 59 narzędzi (w tym 15 z awesome-osint-repos), katalog 425 repozytoriów open source
- Następne: treści i nota o C.A.T., dokumentacja użytkownika, repozytorium GitHub; potem Linux i macOS

