"""Dopisuje do engine/akita/tools.json narzędzia wbudowane z pakietu akita.t (idempotentnie)."""
import json
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "engine" / "akita" / "tools.json"
TXT = r"^[^\x00-\x1f]{1,300}$"
LONG = r"^[^\x00]{1,20000}$"
COORD = r"^[0-9NSEWnsew°'\"′″.,;:@ \t\n-]{3,2000}$|^[0-9bcdefghjkmnpqrstuvwxyz]{4,12}$"
NUM = r"^\d{1,6}$"
D, PX = ["direct", "proxy", "tor"], ["direct", "proxy", "tor", "none"]


def p(name, label, pattern=TXT, required=True, **kw):
    return {"name": name, "label": label, "pattern": pattern, "required": required, **kw}


def f(name, label, required=True):
    return {"name": name, "label": label, "kind": "file", "required": required}


T = {
    # ---------------------------------------------------------------- ludzie
    "multisearch": ("MultiSearch — 69 wyszukiwarek naraz", "Ludzie i tożsamość", "Odnośniki do 69 wyszukiwarek z katalogu C.A.T. (ogólne, społecznościowe, kod, dokumenty, archiwa) plus podpowiedzi z Wikipedii.", [p("fraza", "Fraza"), p("grupa", "Grupa (opcjonalnie)", required=False), p("wikipedia", "Wikipedia", required=False, choices=["tak", "nie"], default="tak")], D, 60),
    "permutator": ("Permutator — loginy i adresy e-mail z imienia i nazwiska", "Ludzie i tożsamość", "Warianty loginów i e-maili (polskie znaki, inicjały, rok), do sprawdzenia w Maigret/Sherlock.", [p("imie", "Imię"), p("nazwisko", "Nazwisko"), p("domeny", "Domeny pocztowe (przecinki)", required=False), p("drugie", "Drugie imię", required=False), p("rok", "Rok urodzenia", r"^\d{2,4}$", required=False)], ["none"], 30),
    "translit": ("Translit — transliteracja nazw", "Ludzie i tożsamość", "Cyrylica ↔ łacina: ISO 9, BGN/PCGN, transkrypcja polska, niemiecka, paszportowa — do wyszukiwania wariantów nazwisk.", [p("tekst", "Tekst", LONG)], ["none"], 30),
    "phonescope": ("PhoneScope — numer telefonu", "Ludzie i tożsamość", "Formaty E.164, kraj, typ numeru (zakresy PL), odnośniki do serwisów wyszukujących i komunikatorów.", [p("numer", "Numer telefonu", r"^[0-9+()\- .]{5,25}$"), p("kraj", "Domyślny kod kraju", r"^\d{1,3}$", required=False, default="48")], ["none"], 30),
    "mailscope": ("MailScope — adres e-mail", "Ludzie i tożsamość", "MX/SPF/DMARC przez DoH, rozpoznanie dostawcy i jednorazówek, Gravatar, odnośniki do wycieków i wyszukiwarek.", [p("email", "Adres e-mail", r"^[^@\s]{1,64}@[A-Za-z0-9.-]{3,253}$")], D, 60),
    "stamp": ("Stamp — analiza nagłówków e-mail", "Ludzie i tożsamość", "Trasa serwerów (Received) z opóźnieniami, SPF/DKIM/DMARC/ARC, niezgodności domen nadawcy, program pocztowy i ukryte znaczniki; relacje do grafu.", [f("plik", "Wiadomość (.eml lub nagłówki .txt)")], ["none"], 60),
    "bazar": ("Bazar — ogłoszenia i serwisy aukcyjne", "Ludzie i tożsamość", "Odnośniki wyszukiwania w 21 serwisach ogłoszeniowych PL/UE/RU/UA, posortowane od najnowszych.", [p("fraza", "Fraza")], ["none"], 30),
    # ---------------------------------------------------------------- www
    "linkscope": ("LinkScope — łańcuch przekierowań i czas z identyfikatorów", "Strony i domeny", "Śledzi przekierowania (HTTP i meta refresh), wykrywa parametry śledzące, odczytuje czas z identyfikatorów X/Twitter, Discord, TikTok, Instagram i znaczników Unix.", [p("url", "Adres URL", r"^\S{4,2000}$"), p("max_skokow", "Maks. przekierowań", NUM, required=False, default="15")], D, 120),
    "timelab": ("TimeLab — historia strony w archiwach", "Strony i domeny", "Wayback Machine (CDX, zmiany treści wg lat), Arquivo.pt, archive.today i zapis bieżącej wersji.", [p("url", "Adres lub domena", r"^\S{3,2000}$")], D, 180),
    "safecheck": ("SafeCheck — podróbki domeny (typosquatting)", "Strony i domeny", "Generuje literówki, homoglify, inne końcówki i przedrostki, sprawdza które istnieją (DoH A/MX) i porównuje z listą ostrzeżeń CERT Polska.", [p("domena", "Domena", r"^[A-Za-z0-9.:/-]{3,253}$"), p("limit", "Maks. wariantów", NUM, required=False, default="400")], D, 300),
    "patternlab": ("PatternLab — identyfikatory w tekście lub pliku", "Strony i domeny", "Wyszukuje e-maile, telefony, PESEL, NIP, REGON, KRS, dowody, IBAN, karty, IMEI, VIN, GPS, IP, URL, adresy krypto i MRZ — z weryfikacją sum kontrolnych.", [f("plik", "Plik (TXT, HTML, CSV, JSON, DOCX)", required=False), p("tekst", "albo tekst", LONG, required=False)], ["none"], 120),
    "traceroute": ("Traceroute — trasa pakietów z położeniem skoków", "Strony i domeny", "Systemowy tracert (-d) z operatorem, AS, krajem i przybliżonym położeniem każdego publicznego skoku (ipwho.is); mapa trasy w HUB. Tylko bezpośrednio: ICMP nie przechodzi przez proxy ani Tor.", [p("host", "Domena lub IP", r"^[A-Za-z0-9.:-]{1,253}$"), p("max_skokow", "Maks. skoków", r"^\d{1,2}$", required=False, default="30")], ["direct"], 300),
    "myip": ("MyIP — adres widoczny w Internecie", "Strony i domeny", "Sprawdza, jakim adresem IP wychodzi wybrana trasa (bezpośrednio, proxy, Tor).", [], D, 60),
    # ---------------------------------------------------------------- firmy
    "registrypl": ("RegistryPL — Biała lista VAT i KRS", "Firmy i finanse", "Wykaz podatników VAT (status, rachunki, reprezentanci) i aktualny odpis KRS (zarząd, wspólnicy, kapitał); relacje do grafu sprawy.", [p("nip", "NIP", r"^[0-9 -]{10,13}$", required=False), p("regon", "REGON", r"^\d{9}(\d{5})?$", required=False), p("krs", "KRS", r"^\d{1,10}$", required=False)], D, 120),
    "corpscope": ("CorpScope — firmy na świecie (GLEIF, sankcje)", "Firmy i finanse", "Wyszukiwanie w GLEIF (LEI, spółki matki), opcjonalnie OpenSanctions (klucz), odnośniki do OpenCorporates, ICIJ, Companies House i list sankcyjnych.", [p("nazwa", "Nazwa firmy", required=False), p("lei", "albo LEI", r"^[A-Z0-9]{20}$", required=False)], D, 120),
    "chainlab": ("ChainLab — adres kryptowalutowy", "Firmy i finanse", "Walidacja adresu Bitcoin (Base58/bech32) i Ethereum, saldo, ostatnie transakcje i relacje przepływów (Blockstream, Blockscout).", [p("adres", "Adres BTC lub ETH", r"^[A-Za-z0-9]{25,90}$")], D, 120),
    # ---------------------------------------------------------------- geo
    "geoconvert": ("GeoConvert — przeliczanie współrzędnych", "Geolokalizacja", "DD, DMS, DM, UTM, geohash, adres z Nominatim i odnośniki do 9 map (OSM, Google, Mapillary, Geoportal, Sentinel).", [p("wspolrzedne", "Współrzędne (dowolny format) lub geohash", COORD)], D, 60),
    "geoquery": ("GeoQuery — obiekty w okolicy (Overpass)", "Geolokalizacja", "Obiekty OpenStreetMap wg tagów w promieniu od punktu, posortowane wg odległości.", [p("wspolrzedne", "Współrzędne", COORD), p("tagi", "Tagi OSM (np. amenity=cafe;cuisine=pizza)", r"^[\w:=; -]{1,200}$", required=False, default="amenity"), p("promien", "Promień [m]", NUM, required=False, default="300")], D, 180),
    "gnomon": ("Gnomon — Słońce, cień i Księżyc", "Geolokalizacja", "Pozycja Słońca, kierunek i długość cienia w danym czasie, przebieg dobowy, wschód/zachód, faza Księżyca — do chronolokalizacji zdjęć.", [p("wspolrzedne", "Współrzędne", COORD), p("czas", "Czas ISO (np. 2026-06-21T14:30:00+02:00)", r"^[0-9T:+.Z -]{10,35}$", required=False), p("wysokosc_obiektu", "Wysokość obiektu [m]", r"^\d+(\.\d+)?$", required=False)], D, 60),
    "eter": ("Eter — położenie sieci Wi‑Fi i stacji bazowych", "Geolokalizacja", "Geolokalizacja BSSID lub komórki GSM/LTE w BeaconDB, producent karty (OUI) i odnośniki do WiGLE, BTSearch, CellMapper.", [p("bssid", "BSSID / MAC (można kilka)", r"^[0-9A-Fa-f:;, -]{12,400}$", required=False), p("mcc", "MCC", NUM, required=False), p("mnc", "MNC", NUM, required=False), p("lac", "LAC/TAC", r"^\d{1,8}$", required=False), p("cid", "Cell ID", r"^\d{1,10}$", required=False)], D, 60),
    "radar": ("Radar — samoloty i zdarzenia w okolicy", "Geolokalizacja", "Statki powietrzne z OpenSky w promieniu, trzęsienia ziemi z USGS i odnośniki do ADS-B Exchange, MarineTraffic, NASA FIRMS, Blitzortung.", [p("wspolrzedne", "Współrzędne", COORD), p("promien_km", "Promień [km]", NUM, required=False, default="50")], D, 120),
    "ais": ("AIS — statki w okolicy", "Geolokalizacja", "Statki z AIS: nazwa, MMSI, IMO, bandera (z oznaczeniem tanich bander), typ, prędkość, kurs, cel podróży; mapa w HUB. Bez klucza: Digitraffic (wody fińskie); z kluczem AISSTREAM_KEY (darmowy, aisstream.io): cały świat na żywo.", [p("wspolrzedne", "Współrzędne", COORD), p("promien_km", "Promień [km]", NUM, required=False, default="30"), p("sekundy", "Czas nasłuchu aisstream [s]", NUM, required=False, default="25")], ["direct"], 240),
    "spectrum": ("Spectrum — do czego służy częstotliwość", "Geolokalizacja", "Tabela przeznaczeń pasm radiowych (offline): radiofonia, lotnictwo, służby, GNSS, ISM, sieci komórkowe, Wi‑Fi, drony.", [p("czestotliwosc", "Częstotliwość (np. 1090 MHz)", r"^[\d.,]{1,12}\s*(?i:hz|khz|mhz|ghz)?$")], ["none"], 30),
    "guardian": ("Guardian — służby i schronienie w okolicy", "Geolokalizacja", "Najbliższa policja, szpital, pogotowie, straż, AED, schrony, apteki i placówki dyplomatyczne (OpenStreetMap).", [p("wspolrzedne", "Współrzędne", COORD), p("promien", "Promień [m]", NUM, required=False, default="2000")], D, 180),
    "raylab": ("RayLab — odległości, namiary i triangulacja", "Geolokalizacja", "Odległości i azymuty między punktami, przecięcia namiarów (`lat, lon @ azymut`), szacowane położenie i rozrzut.", [p("punkty", "Punkty lub namiary (po jednym w wierszu lub ;)", COORD)], ["none"], 30),
    # ---------------------------------------------------------------- media
    "filelab": ("FileLab — metadane i odcisk pliku", "Media i weryfikacja", "Sygnatura typu, sumy kontrolne, EXIF (w tym GPS i numery seryjne), XMP (znaczniki AI), C2PA, metadane PDF/Office, ciągi znaków.", [f("plik", "Plik")], ["none"], 120),
    "lenslab": ("LensLab — odwrotne wyszukiwanie obrazu", "Media i weryfikacja", "Odnośniki do Google Lens, Yandex, Bing, TinEye, Baidu, Sogou, SauceNAO i narzędzi analizy obrazu.", [p("url", "Adres URL obrazu", r"^https?://\S{4,2000}$")], ["none"], 30),
    "factlab": ("FactLab — sprawdzenie w serwisach fact-checkingowych", "Media i weryfikacja", "Odnośniki do Google Fact Check, Demagog, AFP Sprawdzam, Konkret24, EUvsDisinfo i innych; ostrzega o domenach mediów objętych sankcjami.", [p("fraza", "Twierdzenie lub fraza")], ["none"], 30),
    "videolab": ("VideoLab — metadane filmu (yt-dlp)", "Media i weryfikacja", "Metadane filmu z YouTube, X, TikTok, Telegram i ~1800 innych serwisów bez pobierania treści (yt-dlp --dump-json).", [p("url", "Adres URL filmu", r"^https?://\S{4,2000}$")], D, 180),
    # ---------------------------------------------------------------- raport
    "report": ("Raport sprawy (Markdown + HTML)", "Sprawa", "Zbiera przebiegi, ustalenia, powiązania, dowody z sumami SHA-256, znaczniki RFC 3161 i dziennik w raport.md i raport.html (zapisywane jako dowód).", [], ["none"], 120),
}


def main():
    d = json.loads(P.read_text(encoding="utf-8"))
    tools = d["tools"]
    for key, (title, group, desc, params, routes, timeout) in T.items():
        if key == "videolab":
            argv = ["{python}", "-m", "yt_dlp", "--dump-json", "--no-download", "--no-playlist", "{url}"]
            extra = {"requires": {"module": "yt_dlp", "install": "python -m pip install yt-dlp"}}
        else:
            argv = ["{python}", "-m", "akita.t", key] + [f"{x['name']}={{{x['name']}}}" for x in params]
            if key == "report":
                argv.append("sprawa={case}")
            extra = {}
        if key == "ais":
            extra = {"secret_group": "ais", "secrets": [{"name": "AISSTREAM_KEY", "required": False}]}
        if key == "corpscope":
            extra = {"secret_group": "corpscope", "secrets": [{"name": "OPENSANCTIONS_API_KEY", "required": False}]}
        tools[key] = {"title": title, "group": group, "description": desc, "builtin": key != "videolab", "params": params,
                      "argv": argv, "stdout_file": "wynik.json", "network": routes[0], "routes": routes, "timeout": timeout, **extra}
    P.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"tools.json: {len(tools)} narzędzi")


if __name__ == "__main__":
    main()
