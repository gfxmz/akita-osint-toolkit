"""Generuje extension/hub/static/catalog.json z katalogu modułów C.A.T. 8.73 (tools/data) + status w AKITA.
Uruchom ponownie po każdej zmianie mapy AKITA poniżej."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "data" / "cat-8.73.0-module-catalog.js"  # katalog modułów z C.A.T. 8.73 (01_CAT_HUB/module-catalog.js)
OUT = ROOT / "extension" / "hub" / "static" / "catalog.json"

# status: gotowe | częściowo | plan | poza
# open: {"tab": ...} albo {"tool": ...} — dokąd prowadzi karta w HUB
AKITA = {
    # ludzie
    "search":     ("gotowe", "69 wyszukiwarek z katalogu C.A.T. + podpowiedzi Wikipedii", {"tool": "multisearch"}, "KM3"),
    "net":        ("częściowo", "Maigret i Sherlock w Runnerze (po instalacji); serwisy rosyjskie w planie", {"tool": "maigret"}, "KM4"),
    "perm":       ("gotowe", "Loginy i e-maile z imienia i nazwiska (polskie znaki, rok)", {"tool": "permutator"}, "KM3"),
    "mailscope":  ("gotowe", "MX/SPF/DMARC przez DoH, dostawca, jednorazówki, Gravatar, wycieki (odnośniki)", {"tool": "mailscope"}, "KM3"),
    "stamp":      ("gotowe", "Nagłówki e-mail: trasa Received, SPF/DKIM/DMARC/ARC, niezgodności domen", {"tool": "stamp"}, "KM3"),
    "phonescope": ("gotowe", "Formaty, kraj, typ numeru PL, komunikatory i wyszukiwarki", {"tool": "phonescope"}, "KM3"),
    "translit":   ("gotowe", "ISO 9, BGN/PCGN, transkrypcja polska i niemiecka, warianty", {"tool": "translit"}, "KM3"),
    "bazar":      ("częściowo", "Wyszukiwanie w 21 serwisach; obserwacja ogłoszeń wymaga przeglądarki (OLX blokuje zapytania silnika)", {"tool": "bazar"}, "KM4"),
    # www
    "page":       ("gotowe", "PageLab z menu strony: ID śledzące (GA, GTM, Pixel, Metrika, AdSense) z pivotami, kontakty, profile, domeny, formularze; zakładka Strona", {"tab": "strona"}, "KM4"),
    "timelab":    ("gotowe", "Wayback CDX (zmiany treści wg lat), Arquivo.pt, archive.today; RDAP i crt.sh osobno", {"tool": "timelab"}, "KM3"),
    "link":       ("gotowe", "Łańcuch przekierowań, parametry śledzące, czas z identyfikatorów X/Discord/TikTok/Instagram", {"tool": "linkscope"}, "KM3"),
    "yourip":     ("gotowe", "Raport z tropu: 9 źródeł bez kluczy + 3 z kluczem, tabela i relacje do grafu", {"tool": "ipscope"}, "KM3"),
    "traceroute": ("gotowe", "tracert z operatorem, AS, krajem i mapą trasy w HUB", {"tool": "traceroute"}, "KM4"),
    "bezpiecznik": ("gotowe", "Podróbki domeny (literówki, homoglify, TLD) z DoH i listą CERT Polska", {"tool": "safecheck"}, "KM3"),
    "session":    ("gotowe", "Ciasteczka strony w zakładce Przeglądarka (za zgodą)", {"tab": "przegladarka"}, "KM3"),
    "pattern":    ("gotowe", "PESEL, NIP, REGON, dowody, IBAN, karty, IMEI, VIN, GPS, krypto, MRZ — z sumami kontrolnymi", {"tool": "patternlab"}, "KM3"),
    # firmy
    "rejestrpl":  ("gotowe", "Biała lista VAT (nowe API MF) i odpis KRS: zarząd, wspólnicy, rachunki, relacje", {"tool": "registrypl"}, "KM3"),
    "chainlab":   ("gotowe", "Walidacja BTC/ETH, saldo, transakcje i przepływy (Blockstream, Blockscout)", {"tool": "chainlab"}, "KM3"),
    "corpscope":  ("gotowe", "GLEIF (LEI, spółki matki), OpenSanctions z kluczem, odnośniki do rejestrów", {"tool": "corpscope"}, "KM3"),
    # geo
    "geo":        ("gotowe", "DD/DMS/DM/UTM/geohash, adres Nominatim, 9 map; EXIF GPS w FileLab", {"tool": "geoconvert"}, "KM3"),
    "geoquery":   ("gotowe", "Overpass: obiekty OSM wg tagów w promieniu, z odległościami", {"tool": "geoquery"}, "KM3"),
    "guardian":   ("częściowo", "Najbliższe służby, szpitale, AED, schrony (OSM); alerty RCB w planie", {"tool": "guardian"}, "KM4"),
    "raylab":     ("gotowe", "Odległości, azymuty i przecięcia namiarów z rozrzutem", {"tool": "raylab"}, "KM3"),
    "meridian":   ("plan", "Lokalny model GeoCLIP uruchamiany przez Runner", None, "KM5"),
    "radiolab":   ("gotowe", "BeaconDB (Wi-Fi i komórki), producent OUI, odnośniki WiGLE/BTSearch", {"tool": "eter"}, "KM3"),
    "spectrum":   ("gotowe", "Tabela przeznaczeń pasm (offline) z długością fali", {"tool": "spectrum"}, "KM3"),
    "sunlab":     ("gotowe", "Pozycja Słońca, cień, przebieg dobowy, wschód/zachód, faza Księżyca", {"tool": "gnomon"}, "KM3"),
    "tracklab":   ("gotowe", "Radar: samoloty (OpenSky) i trzęsienia ziemi; AIS: statki z banderą (tanie bandery), typem i celem podróży; wszystko na mapie", {"tool": "ais"}, "KM4"),
    # media
    "lab":        ("gotowe", "Sygnatura, sumy, EXIF z GPS i numerami seryjnymi, XMP (znaczniki AI), C2PA, PDF/Office", {"tool": "filelab"}, "KM3"),
    "videolab":   ("częściowo", "Metadane filmu przez yt-dlp; klatki i komentarze w planie", {"tool": "videolab"}, "KM4"),
    "lenslab":    ("częściowo", "Odnośniki do 11 wyszukiwarek obrazem; obróbka fragmentów w planie", {"tool": "lenslab"}, "KM4"),
    "audiolab":   ("plan", "Spektrogram i ENF przez Runner (ffmpeg, numpy)", None, "KM5"),
    "factlab":    ("gotowe", "12 baz fact-checkingowych, ostrzeżenie o mediach objętych sankcjami", {"tool": "factlab"}, "KM3"),
    # raport
    "capture":    ("częściowo", "Menu kontekstowe: zrzut widoku i HTML strony jako dowód; adnotacje w planie", {"tab": "dowody"}, "KM4"),
    "report":     ("gotowe", "Raport sprawy MD + HTML: przebiegi, ustalenia, powiązania, dowody, znaczniki, dziennik", {"tool": "report"}, "KM3"),
    "tablab":     ("gotowe", "Lista kart z kontenerami, zapis jako notatka lub dowód", {"tab": "przegladarka"}, "KM3"),
    "caselab":    ("gotowe", "Karta sprawy i graf powiązań z relacji zwracanych przez narzędzia", {"tab": "sprawa"}, "KM3"),
    "dziennik":   ("gotowe", "LogVault: łańcuch skrótów, eksport, weryfikacja; dowody SHA-256; RFC 3161", {"tab": "log"}, "KM1"),
    # środowisko
    "profile":    ("częściowo", "Adres IP widoczny na każdej trasie (MyIP); parametry przeglądarki w planie", {"tool": "myip"}, "KM4"),
    "persona":    ("częściowo", "Kontenery LibreWolf dla spraw (zakładka Przeglądarka)", {"tab": "przegladarka"}, "KM4"),
    "bastion":    ("poza", "Blokowanie reklam zapewnia LibreWolf (uBlock Origin)", None, "—"),
    "grimoire":   ("poza", "Usuwanie elementów strony zapewnia uBlock Origin (tryb wybierania elementu)", None, "—"),
    "deinstaller": ("poza", "Zbędny: LibreWolf ma własne about:addons", None, "—"),
}
GROUP_DEFAULT_KM = {"ludzie": "KM3", "www": "KM3", "firmy": "KM3", "geo": "KM4", "media": "KM4", "raport": "KM3",
                    "srodowisko": "KM4"}
EXTRA = [  # nowe w AKITA, bez odpowiednika w C.A.T.
    {"key": "runner", "label": "Runner", "name": "AKITA Runner", "group": "akita",
     "description": "Narzędzia zewnętrzne na liście dozwolonych: przypięte repozytoria, venv, Job Object, trasy direct/proxy/Tor, wynik jako dowód.",
     "status": "gotowe", "akita": "Zakładka Narzędzia", "open": {"tab": "narzedzia"}, "km": "KM1"},
    {"key": "scrapers", "label": "Scrapery gfxmz", "name": "Nitter, Telegram, SLR", "group": "akita",
     "description": "nitter-scraper, telegram-scraper (pełna historia, kula śnieżna, analiza sieci), slr-scripts (Open Access, metadane, cytowania).",
     "status": "gotowe", "akita": "7 narzędzi w Runnerze", "open": {"tab": "narzedzia"}, "km": "KM1"},
    {"key": "serwisy", "label": "Serwisy", "name": "Katalog serwisów zewnętrznych", "group": "akita",
     "description": "219 serwisów OSINT z katalogu C.A.T. (mapy, rejestry, media, archiwa) z wyszukiwarką.", "status": "gotowe",
     "akita": "Zakładka Serwisy", "open": {"tab": "serwisy"}, "km": "KM3"},
    {"key": "obserwacje", "label": "Obserwacje", "name": "Obserwacja narzędzi w tle", "group": "akita",
     "description": "Dowolne narzędzie uruchamiane cyklicznie; nowe wiersze wyniku trafiają do dziennika sprawy i powiadomienia.", "status": "gotowe",
     "akita": "Zakładka Narzędzia → Obserwuj", "open": {"tab": "narzedzia"}, "km": "KM4"},
    {"key": "mapa", "label": "Mapa wyników", "name": "Mapa w HUB", "group": "akita",
     "description": "Wyniki ze współrzędnymi (Radar, Traceroute, GeoQuery, Guardian, Eter, GeoConvert) na mapie w odcieniach szarości.", "status": "gotowe",
     "akita": "Przycisk „Mapa” przy wyniku", "open": {"tab": "narzedzia"}, "km": "KM4"},
    {"key": "konsola", "label": "Konsola", "name": "AKITA Konsola", "group": "akita",
     "description": "Polecenia silnika w HUB i w terminalu (akita shell).", "status": "gotowe", "akita": "Zakładka Konsola",
     "open": {"tab": "konsola"}, "km": "KM1"},
]


def main() -> None:
    txt = SRC.read_text(encoding="utf-8")
    mods = json.loads(re.search(r"CAT_MODULES=(\[.*?\]);", txt, re.S).group(1))
    groups = json.loads(re.search(r"CAT_GROUPS=(\[.*?\]);", txt, re.S).group(1))
    out = []
    for m in mods:
        st, note, opn, km = AKITA.get(m["key"], ("plan", "Do przeniesienia", None, GROUP_DEFAULT_KM.get(m.get("group", ""), "KM4")))
        out.append({"key": m["key"], "label": m["label"], "name": m["name"], "group": m.get("group", "inne"),
                    "description": m["description"], "folder": m["folder"], "status": st, "akita": note,
                    "open": opn, "km": km})
    groups = [{"key": "akita", "label": "Nowe w AKITA", "hint": "silnik, Runner, scrapery, konsola"}] + groups + \
             [{"key": "inne", "label": "Pozostałe", "hint": "katalog serwisów, narzędzia profilu"}]
    data = {"source": "C.A.T. 8.73.0 module-catalog.js", "groups": groups, "modules": EXTRA + out}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    from collections import Counter
    print(OUT, Counter(x["status"] for x in data["modules"]))


if __name__ == "__main__":
    main()
