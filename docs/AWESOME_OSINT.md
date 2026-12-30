# Integracja z awesome-osint-repos

Źródło: [osintshifu/awesome-osint-repos](https://github.com/osintshifu/awesome-osint-repos) (lista na licencji MIT; stan z 28.12.2026, 485 repozytoriów). Dziękujemy autorom listy i wszystkich narzędzi.

## Zasada wyboru

1. Tylko licencje open source zgodne z GPL-3.0 projektu AKITA (MIT, BSD, Apache-2.0, MPL-2.0, GPL/AGPL/LGPL, EUPL, Unlicense). Wykluczono 59 repozytoriów bez licencji (domyślnie „wszelkie prawa zastrzeżone”) i 1 na CC-BY-SA-4.0 (licencja dla treści, nie dla kodu).
2. Integracja w silniku tylko dla narzędzi z wydaniem na PyPI, działających bez GUI, z deterministycznym wynikiem (JSON/CSV/TXT) i bez kluczy płatnych API.
3. Każde narzędzie jest instalowane w osobnym venv z przypiętą wersją (`akita tool install <id>`), wersja jest weryfikowana po instalacji; uruchomienie trafia do dziennika sprawy z sumami SHA-256 wyników.

## Zintegrowane narzędzia (0.1-alpha.1)

| id | narzędzie | licencja | wejście |
|---|---|---|---|
| holehe | megadose/holehe 1.61 | GPL-3.0 | e-mail |
| socialscan | iojw/socialscan 2.0.1 | MPL-2.0 | e-mail / login |
| ignorant | megadose/ignorant 1.2 | GPL-3.0 | telefon |
| user-scanner | kaifcodec/user-scanner 1.5.2.8 | MIT | login |
| linkook | JackJuly/linkook 1.1.3 | MIT | login |
| socid | soxoj/socid-extractor 0.1.2 | GPL-3.0 | URL profilu |
| dnstwist | elceef/dnstwist 20250130 | Apache-2.0 | domena |
| puncia | ARPSyndicate/puncia 0.42 | MIT | domena |
| waymore | xnl-h4ck3r/waymore 9.1 | MIT | domena |
| trafilatura | adbar/trafilatura 2.4.0 | Apache-2.0 | URL |
| markitdown | microsoft/markitdown 0.1.10 | MIT | plik |
| gallery-dl | mikf/gallery-dl 1.32.23 | GPL-2.0 | URL |
| shadowfinder | bellingcat/ShadowFinder 0.7.1 | MIT | cień, czas |
| onionsearch | megadose/OnionSearch 1.3 | GPL-3.0 | fraza (tylko Tor) |
| tg-phone | bellingcat/telegram-phone-number-checker 1.2.2 | MIT | telefon (sekrety telegram) |

Dodatkowo Maigret 0.6.7 i Sherlock 0.16.2 przeniesiono z globalnego `pip` do przypiętych venv.

## Katalog w HUB

Zakładka „Repozytoria” pokazuje 425 repozytoriów open source pogrupowanych według kategorii, z licencją, liczbą gwiazdek, typem wejścia i oznaczeniem narzędzi już dostępnych w AKITA. Katalog odświeża `python tools/gen_repos.py <ścieżka do osint-repositories.csv>`.

## Odrzucone mimo licencji

Narzędzia wymagające płatnych kluczy, przeglądarki z GUI lub uprawnień administratora, a także frameworki dublujące funkcje AKITA (SpiderFoot, Recon-ng): są w katalogu, ale bez integracji w silniku.
