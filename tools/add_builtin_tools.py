"""Writes the built-in tools of the akita.t package into engine/akita/tools.json (idempotent)."""
import json
import re
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "engine" / "akita" / "tools.json"
TXT = r"^[^\x00-\x1f]{1,300}$"
LONG = r"^[^\x00]{1,20000}$"
COORD = r"^[0-9NSEWnsew°'\"′″.,;:@ \t\n-]{3,2000}$|^[0-9bcdefghjkmnpqrstuvwxyz]{4,12}$"
NUM = r"^\d{1,6}$"
D = ["direct", "proxy", "tor"]


def p(name, label, pattern=TXT, required=True, **kw):
    return {"name": name, "label": label, "pattern": pattern, "required": required, **kw}


def f(name, label, required=True):
    return {"name": name, "label": label, "kind": "file", "required": required}


PEOPLE, WEB, CORP, GEO, MEDIA, CASE = ("People and identity", "Websites and domains", "Companies and finance",
                                       "Geolocation", "Media and verification", "Case")
T = {
    # ---------------------------------------------------------------- people
    "multisearch": ("MultiSearch — 69 search engines at once", PEOPLE, "Links to 69 search engines from the C.A.T. catalogue (general, social, code, documents, archives) plus Wikipedia suggestions.", [p("query", "Query"), p("group", "Group (optional)", required=False), p("wikipedia", "Wikipedia", required=False, choices=["yes", "no"], default="yes")], D, 60),
    "permutator": ("Permutator — usernames and e-mail addresses from a name", PEOPLE, "Username and e-mail variants (diacritics, initials, year) to check in Maigret/Sherlock.", [p("first_name", "First name"), p("last_name", "Last name"), p("domains", "Mail domains (comma separated)", required=False), p("middle_name", "Middle name", required=False), p("year", "Year of birth", r"^\d{2,4}$", required=False)], ["none"], 30),
    "translit": ("Translit — name transliteration", PEOPLE, "Cyrillic ↔ Latin: ISO 9, BGN/PCGN, Polish, German and passport transcription — for finding surname variants; also repairs mojibake.", [p("text", "Text", LONG)], ["none"], 30),
    "phonescope": ("PhoneScope — phone number", PEOPLE, "E.164 formats, country, number type (PL ranges), links to lookup services and messengers.", [p("number", "Phone number", r"^[0-9+()\- .]{5,25}$"), p("country_code", "Default country code", r"^\d{1,3}$", required=False, default="48")], ["none"], 30),
    "mailscope": ("MailScope — e-mail address", PEOPLE, "MX/SPF/DMARC over DoH, provider and disposable-domain detection, Gravatar, links to breach checkers and search engines.", [p("email", "E-mail address", r"^[^@\s]{1,64}@[A-Za-z0-9.-]{3,253}$")], D, 60),
    "stamp": ("Stamp — e-mail header analysis", PEOPLE, "Server route (Received) with delays, SPF/DKIM/DMARC/ARC, sender domain mismatches, mail client and hidden markers; relations for the graph.", [f("file", "Message (.eml or headers as .txt)")], ["none"], 60),
    "bazar": ("Bazar — classifieds and auction sites", PEOPLE, "Search links for 21 classifieds sites in PL/EU/RU/UA, sorted newest first.", [p("query", "Query")], ["none"], 30),
    # ---------------------------------------------------------------- web
    "linkscope": ("LinkScope — redirect chain and time from identifiers", WEB, "Follows redirects (HTTP and meta refresh), detects tracking parameters, decodes time from X/Twitter, Discord, TikTok, Instagram identifiers and Unix timestamps.", [p("url", "URL", r"^\S{4,2000}$"), p("max_hops", "Max redirects", NUM, required=False, default="15")], D, 120),
    "timelab": ("TimeLab — page history in web archives", WEB, "Wayback Machine (CDX, content changes by year), Arquivo.pt, archive.today and saving the current version.", [p("url", "URL or domain", r"^\S{3,2000}$")], D, 180),
    "safecheck": ("SafeCheck — lookalike domains (typosquatting)", WEB, "Generates typos, homoglyphs, other TLDs and prefixes, checks which exist (DoH A/MX) and compares them with the CERT Polska warning list.", [p("domain", "Domain", r"^[A-Za-z0-9.:/-]{3,253}$"), p("limit", "Max variants", NUM, required=False, default="400")], D, 300),
    "patternlab": ("PatternLab — identifiers in text or a file", WEB, "Finds e-mails, phones, PESEL, NIP, REGON, KRS, ID cards, IBAN, payment cards, IMEI, VIN, GPS, IP, URL, crypto addresses and MRZ — with checksum validation.", [f("file", "File (TXT, HTML, CSV, JSON, DOCX)", required=False), p("text", "or text", LONG, required=False)], ["none"], 120),
    "traceroute": ("Traceroute — packet route with hop locations", WEB, "System tracert (-d) with operator, AS, country and approximate location of every public hop (ipwho.is); route map in the HUB. Direct only: ICMP does not pass through a proxy or Tor.", [p("host", "Domain or IP", r"^[A-Za-z0-9.:-]{1,253}$"), p("max_hops", "Max hops", r"^\d{1,2}$", required=False, default="30")], ["direct"], 300),
    "myip": ("MyIP — address visible on the Internet", WEB, "Shows which IP address the selected route (direct, proxy, Tor) exits from.", [], D, 60),
    # ---------------------------------------------------------------- companies
    "registrypl": ("RegistryPL — Polish VAT white list and KRS", CORP, "VAT taxpayer register (status, bank accounts, representatives) and the current KRS extract (board, shareholders, capital); relations for the case graph.", [p("nip", "NIP", r"^[0-9 -]{10,13}$", required=False), p("regon", "REGON", r"^\d{9}(\d{5})?$", required=False), p("krs", "KRS", r"^\d{1,10}$", required=False)], D, 120),
    "corpscope": ("CorpScope — companies worldwide (GLEIF, sanctions)", CORP, "GLEIF search (LEI, parent companies), optionally OpenSanctions (key), links to OpenCorporates, ICIJ, Companies House and sanctions lists.", [p("name", "Company name", required=False), p("lei", "or LEI", r"^[A-Z0-9]{20}$", required=False)], D, 120),
    "chainlab": ("ChainLab — cryptocurrency address", CORP, "Validates Bitcoin (Base58/bech32) and Ethereum addresses, balance, recent transactions and flow relations (Blockstream, Blockscout).", [p("address", "BTC or ETH address", r"^[A-Za-z0-9]{25,90}$")], D, 120),
    # ---------------------------------------------------------------- geo
    "geoconvert": ("GeoConvert — coordinate conversion", GEO, "DD, DMS, DM, UTM, geohash, address from Nominatim and links to 9 maps (OSM, Google, Mapillary, Geoportal, Sentinel).", [p("coords", "Coordinates (any format) or geohash", COORD)], D, 60),
    "geoquery": ("GeoQuery — nearby objects (Overpass)", GEO, "OpenStreetMap objects by tag within a radius of a point, sorted by distance.", [p("coords", "Coordinates", COORD), p("tags", "OSM tags (e.g. amenity=cafe;cuisine=pizza)", r"^[\w:=; -]{1,200}$", required=False, default="amenity"), p("radius", "Radius [m]", NUM, required=False, default="300")], D, 180),
    "gnomon": ("Gnomon — Sun, shadow and Moon", GEO, "Sun position, shadow direction and length at a given time, daily course, sunrise/sunset, Moon phase — for chronolocating photos.", [p("coords", "Coordinates", COORD), p("time", "ISO time (e.g. 2026-06-21T14:30:00+02:00)", r"^[0-9T:+.Z -]{10,35}$", required=False), p("object_height", "Object height [m]", r"^\d+(\.\d+)?$", required=False)], D, 60),
    "eter": ("Eter — location of Wi‑Fi networks and cell towers", GEO, "Geolocates a BSSID or GSM/LTE cell with BeaconDB, network card vendor (OUI) and links to WiGLE, BTSearch, CellMapper.", [p("bssid", "BSSID / MAC (several allowed)", r"^[0-9A-Fa-f:;, -]{12,400}$", required=False), p("mcc", "MCC", NUM, required=False), p("mnc", "MNC", NUM, required=False), p("lac", "LAC/TAC", r"^\d{1,8}$", required=False), p("cid", "Cell ID", r"^\d{1,10}$", required=False)], D, 60),
    "radar": ("Radar — aircraft and events nearby", GEO, "Aircraft from OpenSky within a radius, earthquakes from USGS and links to ADS-B Exchange, MarineTraffic, NASA FIRMS, Blitzortung.", [p("coords", "Coordinates", COORD), p("radius_km", "Radius [km]", NUM, required=False, default="50")], D, 120),
    "ais": ("AIS — ships nearby", GEO, "Ships from AIS: name, MMSI, IMO, flag (flags of convenience marked), type, speed, course, destination; map in the HUB. Without a key: Digitraffic (Finnish waters); with AISSTREAM_KEY (free, aisstream.io): live worldwide.", [p("coords", "Coordinates", COORD), p("radius_km", "Radius [km]", NUM, required=False, default="30"), p("seconds", "aisstream listening time [s]", NUM, required=False, default="25")], ["direct"], 240),
    "spectrum": ("Spectrum — what a frequency is used for", GEO, "Radio band allocation table (offline): broadcasting, aviation, public services, GNSS, ISM, cellular, Wi‑Fi, drones.", [p("frequency", "Frequency (e.g. 1090 MHz)", r"^[\d.,]{1,12}\s*(?i:hz|khz|mhz|ghz)?$")], ["none"], 30),
    "guardian": ("Guardian — emergency services and shelter nearby", GEO, "Nearest police, hospital, ambulance, fire station, AED, shelters, pharmacies and diplomatic missions (OpenStreetMap).", [p("coords", "Coordinates", COORD), p("radius", "Radius [m]", NUM, required=False, default="2000")], D, 180),
    "raylab": ("RayLab — distances, bearings and triangulation", GEO, "Distances and azimuths between points, bearing intersections (`lat, lon @ azimuth`), estimated position and spread.", [p("points", "Points or bearings (one per line or ;)", COORD)], ["none"], 30),
    # ---------------------------------------------------------------- media
    "filelab": ("FileLab — file metadata and fingerprint", MEDIA, "Type signature, checksums, EXIF (including GPS and serial numbers), XMP (AI markers), C2PA, PDF/Office metadata, strings.", [f("file", "File")], ["none"], 120),
    "lenslab": ("LensLab — reverse image search", MEDIA, "Links to Google Lens, Yandex, Bing, TinEye, Baidu, Sogou, SauceNAO and image analysis tools.", [p("url", "Image URL", r"^https?://\S{4,2000}$")], ["none"], 30),
    "factlab": ("FactLab — fact-checking services", MEDIA, "Links to Google Fact Check, Demagog, AFP Sprawdzam, Konkret24, EUvsDisinfo and others; warns about sanctioned media domains.", [p("query", "Claim or query")], ["none"], 30),
    "videolab": ("VideoLab — video metadata (yt-dlp)", MEDIA, "Video metadata from YouTube, X, TikTok, Telegram and ~1800 other sites without downloading the content (yt-dlp --dump-json).", [p("url", "Video URL", r"^https?://\S{4,2000}$")], D, 180),
    # ---------------------------------------------------------------- report
    "report": ("Case report (Markdown + HTML)", CASE, "Collects runs, findings, relations, evidence with SHA-256 checksums, RFC 3161 timestamps and the log into report.md and report.html (saved as evidence).", [], ["none"], 120),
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
                argv.append("case={case}")
            extra = {}
        if key == "ais":
            extra = {"secret_group": "ais", "secrets": [{"name": "AISSTREAM_KEY", "required": False}]}
        if key == "corpscope":
            extra = {"secret_group": "corpscope", "secrets": [{"name": "OPENSANCTIONS_API_KEY", "required": False}]}
        tools[key] = {"title": title, "group": group, "description": desc, "builtin": key != "videolab", "params": params,
                      "argv": argv, "stdout_file": "result.json", "network": routes[0], "routes": routes, "timeout": timeout, **extra}
    for t in tools.values():  # legacy output file names
        sf = t.get("stdout_file") or ""
        if sf.startswith("wynik_"):
            t["stdout_file"] = sf[len("wynik_"):]
    text = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    text = re.sub(r"\{out\}/wynik_", "{out}/", text)
    P.write_text(text, encoding="utf-8")
    print(f"tools.json: {len(tools)} tools")


if __name__ == "__main__":
    main()
