# Rekordy decyzji architektonicznych (ADR)

Format: kontekst, decyzja, konsekwencje, odrzucone warianty. Status: przyjęta 2026-12-29.

## ADR-001 Nazwa i ciągłość

AKITA — Advanced Kit for Intelligence & Threat Analysis — jest następcą C.A.T. v8.73.0. C.A.T. pozostaje osobnym, zamrożonym projektem referencyjnym (poza repozytorium AKITA); z C.A.T. przeniesiono katalog modułów (`tools/data/`) i katalog serwisów (`extension/hub/static/external.json`). Dokumentacja AKITA zawiera notę o pochodzeniu z C.A.T. i uzasadnienie zmian.

## ADR-002 Jedna przeglądarka: LibreWolf

Wersja 9.x działa wyłącznie w LibreWolf (Gecko, MV3). Dzięki temu można korzystać z kontenerów, stałych ID (`gecko.id`) i strony tła z DOM bez kompromisów. Konsekwencja: brak `debugger`, `offscreen`, `pageCapture` i `favicon`, więc trzeba przepisać PageCapture, TimeLab i TabLab, a Personas oprzeć na kontenerach. Odrzucono: wspólny build Brave i LibreWolf, bo podwaja koszt testów.

## ADR-003 Silnik + dwa interfejsy

Lokalny silnik w Pythonie przechowuje sprawy, dowody, LogVault, notatki i Runnera. Interfejsy to rozszerzenia LibreWolf i CLI `akita`. Moduły oparte na API przenoszą logikę do silnika. Uzasadnienie: jedna logika, jeden rejestr dowodów, dostęp do ekosystemu OSINT w Pythonie. Odrzucono: osobny program terminalowy (podwójna logika) oraz Go i Rust (odcięcie od narzędzi Pythona).

## ADR-004 Grupowanie rozszerzeń

7 rozszerzeń według dziedziny i zakresu uprawnień: Rdzeń, Sieć, Tożsamość, Media, GEOINT, Podmioty, Strona WWW, z Personas osobno. Rdzeń z rejestrem dowodów nie ma dostępu do stron WWW. Odrzucono: 45 osobnych rozszerzeń (45 granic zaufania, 45 stron tła).

## ADR-005 TypeScript etapami

Nowy kod powstaje w TypeScript w trybie `strict`. Stary JS najpierw dostaje `checkJs`, a na `.ts` przechodzi przy pierwszej istotnej zmianie. Wiadomości między komponentami są walidowane w czasie działania według schematu. Odrzucono: przepisanie całości naraz, bo przy braku testów to zbyt duże ryzyko regresji.

## ADR-006 Build bez frameworka

Własny skrypt z esbuild, pnpm z blokadą wersji, SBOM (CycloneDX), powtarzalne XPI. Odrzucono: WXT, bo wnosi duży łańcuch zależności.

## ADR-007 Silnik bez zależności zewnętrznych w rdzeniu

Rdzeń silnika używa tylko biblioteki standardowej Pythona (sqlite3, hashlib, json, argparse). Zależności dopuszcza się wyłącznie w wtyczkach i narzędziach Runnera, każde w osobnym venv. Uzasadnienie: łańcuch dostaw i audytowalność.

## ADR-008 Dowody i rejestr

Dowody leżą w magazynie adresowanym skrótem SHA-256, tylko do dopisywania. LogVault to tabela z łańcuchem skrótów (każdy wpis zawiera skrót poprzedniego), weryfikowana poleceniem `akita log verify`. Znaczniki RFC 3161 przychodzą w późniejszym etapie.

## ADR-009 Notatnik na plikach Markdown

Notatki to pliki `.md` z frontmatter YAML w folderze zgodnym z Obsidianem. Silnik zapisuje je wyłącznie w folderze notatek, a skrót każdej zapisanej wersji trafia do LogVault.

## ADR-010 Kolejność platform

Najpierw Windows, bo tam właściciel testuje od razu. Potem Linux, a macOS na końcu.

## ADR-011 Bastion i Android

Blokowanie reklam przejmuje uBlock Origin wbudowany w LibreWolf, a z Bastionu zostaje autoconsent. Aplikacje Android przechodzą do osobnego repozytorium, a z AKITA łączy je wersjonowany schemat wymiany danych.
