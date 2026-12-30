# Proces dochodzenia w AKITA

Od wersji 0.1-alpha.1 interfejs AKITA (HUB w LibreWolf, CLI i tryb pełnoekranowy w terminalu) odwzorowuje przebieg dochodzenia otwartoźródłowego. Nie ma już równorzędnych zakładek z narzędziami. Jest Tablica sprawy i osiem etapów, a narzędzia i katalogi źródeł są pomocnicze.

## Podstawa metodologiczna

Szkielet to Protokół z Berkeley o cyfrowych dochodzeniach otwartoźródłowych (Berkeley Protocol on Digital Open Source Investigations), wydany w 2022 roku przez Biuro Wysokiego Komisarza ONZ ds. Praw Człowieka i Human Rights Center Uniwersytetu Kalifornijskiego w Berkeley: <https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf>.

Protokół opisuje sześć faz dochodzenia: rozpoznanie w sieci, ocenę wstępną, zbieranie, zabezpieczenie, weryfikację i analizę dochodzeniową. Fazy tworzą cykl powtarzany wiele razy, bo nowe informacje otwierają nowe tropy. Każdą fazę trzeba dokumentować.

Z klasycznego cyklu wywiadowczego (<https://www.intelligence.gov/how-the-ic-works>) AKITA bierze etap planowania na początku i raport na końcu.

Ocena wiarygodności źródła i informacji używa skali Admiralicji (A–F dla źródła, 1–6 dla informacji), standardowej w analizie wywiadowczej.

## Etapy

| nr | etap | cel | w HUB | w CLI |
|---|---|---|---|---|
| 0 | Plan | pytania badawcze, zakres, ograniczenia prawne i etyczne, hipotezy | Plan | `akita plan set / hipoteza / status` |
| 1 | Rozpoznanie | wyszukiwanie i monitorowanie | Rozpoznanie, Narzędzia, Źródła | `akita suggest`, `akita tool`, `akita sources` |
| 2 | Ocena wstępna | czy zbierać: istotność, proporcjonalność, prywatność | Ocena wstępna | `akita triage add / collect / reject` |
| 3 | Zbieranie | zrzuty, HTML, PageLab, wyniki narzędzi | Zbieranie (PageLab), menu kontekstowe | `akita task run`, `akita tool start` |
| 4 | Zabezpieczenie | SHA-256, LogVault, znaczniki czasu RFC 3161 | Zabezpieczenie, LogVault | `akita evidence`, `akita log`, `akita stamp` |
| 5 | Weryfikacja | źródło, plik, treść | Weryfikacja (karty) | `akita verify set / list` |
| 6 | Analiza | graf, mapa, hipotezy, luki | Analiza (graf), Notatnik | `akita graph`, `akita note` |
| 7 | Raport | wnioski z odniesieniami do dowodów | Raport | `akita report` |

Bieżący etap sprawy AKITA wyznacza sama, jako pierwszy etap z zaległościami: brak pytań badawczych, znaleziska czekające na ocenę, działające narzędzia, dowody bez weryfikacji, otwarte hipotezy.

## Układ HUB

- Strona główna: Moduły C.A.T. pogrupowane według kategorii (kliknięcie logo wraca na nią).
- Górny pasek: etapy 0–7 od lewej do prawej. Każdy etap pokazuje na górze listę przypisanych mu narzędzi; kliknięcie otwiera narzędzie.
- Menu po lewej: Tablica, Notatnik, LogVault, Narzędzia, Źródła (Serwisy, Repozytoria), System (Przeglądarka), Konsola.

## Tablica

Strona startowa HUB i polecenia `akita status` oraz `akita board`.

- **Pasek ośmiu etapów** z licznikami. Kliknięcie przenosi do etapu.
- **Ostrzeżenia metodologiczne**, na przykład: dowody bez pozytywnej weryfikacji nie powinny trafić do wniosków.
- **Zadania w trzech kolumnach:** Do zrobienia, W toku, Ustalone. Zadania przeciąga się między kolumnami. Każde zadanie ma etap i może mieć narzędzie z parametrami. „Uruchom” startuje narzędzie w tle i przenosi zadanie do W toku. Po zakończeniu przebiegu zadanie samo przechodzi do Ustalone z wynikiem, a przy błędzie wraca do Do zrobienia.
- **Przypięte elementy:** domena, IP, konto, osoba, miejsce, URL, dowód, notatka, wynik albo tekst.
- **Działające narzędzia** i ostatnie zdarzenia z LogVault.

## Łańcuch dowodowy

- **Zapis tablicy:** stan jest w `%LOCALAPPDATA%\AKITA\tablica\<sprawa>.json`.
- **Dziennik:** każda zmiana (zadanie, decyzja oceny wstępnej, karta weryfikacji, plan, przypięcie) trafia do LogVault z polem `etap`.
- **Etapy czynności silnika:** czynności silnika też dostają etap automatycznie. Utworzenie sprawy to plan, dodanie dowodu i znacznik czasu to zabezpieczenie, przebieg narzędzia to zbieranie, a raport to raport.
- **Raport:** zawiera sekcję „Przebieg dochodzenia (Protokół z Berkeley)”. Są w niej liczby czynności w każdej fazie, plan, hipotezy, decyzje oceny wstępnej z uzasadnieniami i karty weryfikacji dowodów.

## Ocena wstępna

Protokół z Berkeley wymaga oceny przed zbieraniem, żeby unikać nadmiernego gromadzenia danych i chronić prywatność. W AKITA:

- decyzja „zbierz” albo „odrzuć” wymaga uzasadnienia;
- decyzja „zbierz” tworzy zadanie „Zabezpiecz: …” w etapie Zbieranie.

## Weryfikacja

Karta weryfikacji dowodu ma trzy wymiary z Protokołu:

1. Źródło: wiarygodność A–F.
2. Plik: metadane, ślady edycji, zgodność sumy (opis).
3. Treść: miejsce, czas, spójność z innymi źródłami (opis i ocena informacji 1–6).

Werdykt: w toku, zweryfikowany albo odrzucony.

## Paleta Ctrl+K

W HUB i w trybie terminalowym. Wklejasz trop (e-mail, domenę, login, telefon, URL, IP, współrzędne, NIP, skrót pliku), a AKITA:

- rozpoznaje typ;
- podpowiada narzędzia z gotowymi parametrami: uruchom albo dodaj na tablicę;
- pozwala dodać trop do oceny wstępnej, przypiąć go albo zapisać w dzienniku.

## CLI: ściągawka

```text
akita case new "Tytuł sprawy"
akita plan set --pytanie "Kto stoi za domeną X?" --zakres "domena X" --ograniczenia "tylko źródła publiczne"
akita plan hipoteza "Domenę zarejestrowała firma Y"
akita status                          # Tablica w terminalu
akita suggest example.com             # podpowiedzi narzędzi
akita suggest example.com --run 1     # uruchom pierwszą jako zadanie
akita suggest jan@example.com --task  # wszystkie podpowiedzi jako zadania
akita task add "Ustalić rejestratora" --tool rdap -p trop=example.com
akita task run z-1a2b3c
akita board
akita triage add https://example.com/kontakt --label "Strona kontaktowa"
akita triage collect o-4d5e6f "istotne dla pytania 1, publiczne"
akita evidence add zrzut.png --source https://example.com
akita verify set 3f2a9c1b --source B --info 2 --content "zgodne z RDAP" --verdict zweryfikowany
akita pin add domena example.com --ref https://example.com
akita graph --format graphml -o graf.graphml   # do Gephi / yEd
akita report
akita sources --repos dnstwist        # katalog repozytoriów open source
akita tui                             # tryb pełnoekranowy
akita shell                           # konsola (zaawansowane)
```

Każde polecenie przyjmuje `--json` do skryptów.

## Zgodność HUB i CLI

Każda metoda silnika dostępna dla HUB ma odpowiednik w CLI. Mapę zawiera `PARITY` w `engine/akita/cli_process.py`, a test `ParityTest` (engine/tests/test_board.py) nie przejdzie, jeśli nowa funkcja HUB nie dostanie polecenia CLI.

Wyjątkami są funkcje samej przeglądarki: lista kart, ciasteczka, kontenery i menu kontekstowe na stronie.

## Tryb pełnoekranowy (TUI)

`akita tui` korzysta z biblioteki Textual (MIT), instalowanej razem z silnikiem (`install.ps1` instaluje `akita-engine[tui]`). Ma zakładki Tablica, Podpowiedzi, Ocena wstępna, Weryfikacja i Dziennik oraz pole poleceń (Ctrl+K):

- `zadanie <tytuł>`, `ustalone <id>`, `uruchom <id>`
- `ocena <adres>`, `zbierz <id> <uzasadnienie>`, `odrzuć <id> <uzasadnienie>`
- `przypnij <tekst>`, `hipoteza <tekst>`, `pytanie <tekst>`
- `weryfikuj <sha> B2 zweryfikowany`, `raport`

Każdy inny tekst jest traktowany jako trop i daje podpowiedzi narzędzi. Klawisze: 1–4 przełączają zakładki, r odświeża, q kończy.
