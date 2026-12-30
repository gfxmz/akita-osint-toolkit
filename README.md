# AKITA — Advanced Kit for Intelligence & Threat Analysis

Wersja 0.1-alpha.1 · LibreWolf + lokalny silnik · Windows (Linux i macOS później) · GPL-3.0

AKITA jest następcą C.A.T. v8.73.0 (Brave). C.A.T. pozostaje osobnym, zamrożonym projektem referencyjnym; z niego pochodzą katalog modułów i katalog serwisów. Nota o pochodzeniu i uzasadnienie zmian powstaną w etapie treści (KM5). Plan: `plans/README.md`. Decyzje: `docs/adr/README.md`.

## Co działa w 0.1-alpha.1

- **Interfejs według procesu dochodzenia** (Protokół z Berkeley + cykl wywiadowczy, opis w `docs/PROCES.md`):
  - Tablica sprawy jako strona startowa: osiem etapów z licznikami, ostrzeżenia metodologiczne, zadania w kolumnach Do zrobienia, W toku i Ustalone (z uruchamianiem narzędzi), przypięte elementy;
  - etapy w menu: 0 Plan, 1 Rozpoznanie, 2 Ocena wstępna, 3 Zbieranie, 4 Zabezpieczenie, 5 Weryfikacja (karty A–F/1–6), 6 Analiza, 7 Raport;
  - menu pomocnicze: Narzędzia, Źródła, System; Konsola na końcu jako opcja zaawansowana;
  - paleta Ctrl+K: rozpoznaje typ tropu i podpowiada narzędzia.
- **AKITA CLI jako pełnoprawny interfejs:** `akita status`, `board`, `task`, `pin`, `plan`, `triage`, `verify`, `suggest`, `graph` (GraphML/DOT), `report`, `sources` oraz tryb pełnoekranowy `akita tui` (Textual). Test zgodności pilnuje, by każda funkcja HUB miała polecenie CLI.
- **Raport z sekcją „Przebieg dochodzenia”:** fazy, plan, hipotezy, decyzje oceny wstępnej i karty weryfikacji.
- **15 narzędzi open source z awesome-osint-repos** (holehe, dnstwist, waymore, markitdown, ShadowFinder, OnionSearch i inne), w osobnych środowiskach z przypiętymi wersjami. Do tego katalog 425 repozytoriów (`docs/AWESOME_OSINT.md`).

- Silnik `akita` (Python 3.11+, tylko biblioteka standardowa): sprawy, dowody adresowane SHA-256 (tylko do odczytu), LogVault z łańcuchem skrótów (SQLite, wyzwalacze blokują UPDATE/DELETE), notatki Markdown zgodne z Obsidianem, dziennik dnia.
- Runner: uruchamia wyłącznie narzędzia z listy dozwolonych (`engine/akita/tools.json` + własne w `%LOCALAPPDATA%\AKITA\narzedzia.json`), bez powłoki, z walidacją wartości wzorcem i limitem czasu (zabija całe drzewo procesów). Wynik zostaje dowodem, uruchomienie trafia do LogVault.
  - wbudowane: `dns`, `rdap`, `crtsh` (subdomeny z Certificate Transparency), `headers`;
  - opcjonalne: `maigret`, `sherlock` (aktywne po `pip install`).
  - z repozytoriów gfxmz, na przypiętych commitach i we własnych venv: `nitter` (nitter-scraper), `telegram-fetch`, `telegram-crawl` i `telegram-network` (telegram-scraper) oraz `slr-oa`, `slr-metadata` i `slr-snowball` (slr-scripts). Instrukcje są w `docs/NARZEDZIA.md`.
- Zadania w tle (`akita tool start`, zakładka Narzędzia w HUB) z podglądem na żywo i przerywaniem. Sekrety (np. klucze Telegrama) są przechowywane w Menedżerze poświadczeń Windows.
- Izolacja narzędzi: każdy przebieg działa w Windows Job Object (domyślnie limit 4 GB pamięci i 64 procesów, zamknięcie zabija całe drzewo procesów); szczyt pamięci trafia do manifestu.
- Trasy ruchu dla każdego przebiegu: bezpośrednio, proxy, Tor (SOCKS5 z rozwiązywaniem nazw przez proxy) lub offline; wybór w HUB albo `--route tor` w CLI, konfiguracja w `%LOCALAPPDATA%\AKITA\ustawienia.json`.
- 28 narzędzi wbudowanych (`python -m akita.t`, tylko biblioteka standardowa) — odpowiedniki modułów C.A.T.:
  - ludzie: MultiSearch (69 wyszukiwarek), PerMutator, Transliterator, PhoneScope, MailScope, Stamp (nagłówki e-mail), Bazar;
  - strony i domeny: IPScope, LinkScope, TimeLab, SafeCheck (z listą CERT Polska), PatternLab, MyIP, Traceroute;
  - firmy: RegistryPL (Biała lista VAT — nowe API MF, KRS), CorpScope (GLEIF, OpenSanctions), ChainLab (BTC, ETH);
  - geolokalizacja: GeoConvert, GeoQuery (Overpass), Gnomon (Słońce, cień, Księżyc), Eter (BeaconDB), Radar (OpenSky, USGS), Spectrum, Guardian, RayLab;
  - media: FileLab (EXIF z GPS, XMP, C2PA, PDF, Office), LensLab, FactLab, VideoLab (yt-dlp);
  - Raport sprawy (Markdown + HTML).
- Narzędzia zwracają tabelę ustaleń i listę relacji; HUB składa z nich graf powiązań sprawy (zakładka Sprawa).
- Zakładki Serwisy (219 serwisów z katalogu C.A.T.) i Przeglądarka (lista kart z kontenerami, ciasteczka, kontener dla sprawy).
- Mapa wyników w HUB (Leaflet lokalnie, podkład w odcieniach szarości): Radar, Traceroute (trasa z AS i krajami), GeoQuery, Guardian, Eter, GeoConvert.
- Obserwacje: dowolne narzędzie uruchamiane cyklicznie w tle; nowe wiersze trafiają do dziennika sprawy i powiadomienia.
- Menu kontekstowe: „analizuj zaznaczenie” rozpoznaje e-mail, adres krypto, współrzędne, IP/AS/domenę, URL, NIP, telefon, cyrylicę i uruchamia właściwe narzędzie; „prześledź link” uruchamia LinkScope.
- PageLab (menu strony „AKITA: PageLab — analiza strony”): identyfikatory śledzące (Google Analytics, GTM, AdSense, Meta Pixel, Yandex Metrika, weryfikacje) z odnośnikami do stron z tym samym ID, kontakty, NIP/KRS, profile społecznościowe, domeny zewnętrzne, formularze, ramki i JSON-LD; wynik w zakładce Strona i jako dowód.
- Traceroute oznacza skoki anycast/CDN (położenie z bazy sprzeczne z opóźnieniem).
- Testy: `python -W ignore -m unittest discover -s tests` (silnik), `npm test` (PageLab w jsdom), `python tools\e2e_tools.py` (wszystkie narzędzia przez Runner, wymaga sieci).
- AIS: statki w okolicy z banderą (z oznaczeniem tanich bander), typem, kursem i celem podróży. Bez klucza: Digitraffic (wody fińskie); z darmowym kluczem aisstream.io (`akita secret set ais AISSTREAM_KEY`): cały świat.
- Notatnik na CodeMirror 6: podświetlanie Markdown, wyszukiwanie (Ctrl+F), Ctrl+S, Ctrl+klik na `[[wikilink]]`.
- `akita shell`: interaktywna konsola.
- Host native messaging `com.akita.engine` (stdin/stdout, bez otwartych portów), rejestrowany w HKCU pod kluczami LibreWolf i Mozilla.
- Rozszerzenie AKITA HUB (`hub@akita-cat`, MV3, `background.scripts`) z zakładkami Sprawa, Dowody, LogVault, Notatnik (edytor z podglądem i `[[wikilinkami]]`), Narzędzia i Konsola. Menu kontekstowe strony: zrzut widoku jako dowód, HTML strony jako dowód, zaznaczenie do dziennika.

## Instalacja (Windows)

1. Zainstaluj Python 3.11+, Node.js 20+ (`winget install OpenJS.NodeJS.LTS`, potrzebny tylko do zbudowania rozszerzenia) i LibreWolf (`winget install LibreWolf.LibreWolf`).
2. W PowerShell, w folderze repozytorium:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

   Skrypt instaluje silnik, uruchamia testy, rejestruje host, buduje `dist\akita-hub-0.1-alpha.1.xpi` i otwiera `about:debugging`.
3. W LibreWolf masz dwie drogi:
   - test: `about:debugging` → „Załaduj tymczasowy dodatek” → `extension\hub\build\manifest.json` (folder powstaje po `install.ps1` albo `python tools\build_xpi.py`);
   - na stałe: `about:config` → `xpinstall.signatures.required = false`, potem `about:addons` → „Zainstaluj dodatek z pliku” → plik XPI.
4. Kliknij ikonę AKITA na pasku narzędzi.

Odinstalowanie: `.\install.ps1 -Uninstall` (dane spraw zostają).

## Scenariusz testowy

1. HUB → „+ nowa” → sprawa „Test 1”.
2. Otwórz dowolną stronę, kliknij prawym przyciskiem → „AKITA: zrzut widoku jako dowód”. Na ikonie pojawi się „OK”.
3. HUB → Dowody: plik PNG z SHA-256 → „Weryfikuj integralność”.
4. Narzędzia → `RDAP` → `example.com` → Uruchom. Wynik ląduje w dowodach i w LogVault.
5. Notatnik → nowa notatka „Hipotezy” → wpisz `[[Źródła]]` → kliknij link w podglądzie → Ctrl+S.
6. Konsola → `log verify`, `case show`, `tool run crtsh example.com`.
7. Narzędzia → RegistryPL (KRS 0000028860), ChainLab, GeoQuery; potem Sprawa → „Pokaż graf powiązań” i „Raport sprawy”.
8. W terminalu: `akita shell`, a potem `log list -n 10`. Folder `%LOCALAPPDATA%\AKITA\notatki\test-1` można otworzyć w Obsidianie.

## CLI

```text
akita case new "tytuł" | use <slug> | list | show
akita evidence add <plik> [--source URL] | list | verify
akita log list [-n N] [--all] | verify | export
akita note add "tekst" | new "tytuł" [--body ...] | list
akita tool list | info | install | run | start | jobs | status | cancel | login
akita secret set <grupa> <NAZWA> | list | delete
akita host install | uninstall | status
akita status | board | tui
akita plan show | set --pytanie ... --zakres ... --ograniczenia ... | hipoteza "..." | status <id> <stan>
akita task add "tytuł" [--stage N] [--tool X -p k=v] | list | move <id> <kolumna> | done <id> | run <id> | rm <id>
akita triage add <adres> | list | collect <id> "uzasadnienie" | reject <id> "uzasadnienie"
akita verify list | set <sha> --source A-F --info 1-6 [--verdict zweryfikowany]
akita pin add <rodzaj> "etykieta" [--ref ...] | list | rm <id>
akita suggest <trop> [--run N] [--task]
akita graph [--format tree|graphml|dot|json] [-o plik]
akita report
akita sources [fraza] [--repos]
akita shell                      # konsola (zaawansowane)
akita --json <polecenie>
```

Dane: `%LOCALAPPDATA%\AKITA` (zmienna `AKITA_HOME`), notatki w `notatki\<sprawa>` (zmienna `AKITA_NOTES`).

## Struktura

```text
engine/      silnik Python + CLI + host + Runner + testy
extension/   rozszerzenia LibreWolf; hub/: src/*.ts (TypeScript strict), static/ (HTML, CSS, manifest), build/ (wynik esbuild)
tools/       build_xpi.py (walidacja manifestów i budowanie XPI)
docs/adr/    decyzje architektoniczne
plans/       plan główny i kamienie milowe
```

## Testy

```powershell
cd engine; python -m unittest discover -s tests -v
```
