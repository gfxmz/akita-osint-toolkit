"""Generates extension/hub/static/catalog.json from the C.A.T. 8.73 module catalog (tools/data) plus the AKITA status.

The source file is kept verbatim from C.A.T. (Polish); English names, descriptions and group labels are defined here.
Run again after every change to the AKITA map below.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tools" / "data" / "cat-8.73.0-module-catalog.js"  # module catalog from C.A.T. 8.73 (01_CAT_HUB/module-catalog.js)
OUT = ROOT / "extension" / "hub" / "static" / "catalog.json"

# status: ready | partial | plan | out
# open: {"tab": ...} or {"tool": ...} - where the card leads in the hub
AKITA = {
    # people
    "search":     ("ready", "69 search engines from the C.A.T. catalog + Wikipedia suggestions", {"tool": "multisearch"}, "KM3"),
    "net":        ("partial", "Maigret and Sherlock in the Runner (after installation); Russian services planned", {"tool": "maigret"}, "KM4"),
    "perm":       ("ready", "Logins and e-mails from first and last name (diacritics, year)", {"tool": "permutator"}, "KM3"),
    "mailscope":  ("ready", "MX/SPF/DMARC via DoH, provider, disposable addresses, Gravatar, breaches (links)", {"tool": "mailscope"}, "KM3"),
    "stamp":      ("ready", "E-mail headers: Received route, SPF/DKIM/DMARC/ARC, domain mismatches", {"tool": "stamp"}, "KM3"),
    "phonescope": ("ready", "Formats, country, Polish number type, messengers and search engines", {"tool": "phonescope"}, "KM3"),
    "translit":   ("ready", "ISO 9, BGN/PCGN, Polish and German transcription, variants", {"tool": "translit"}, "KM3"),
    "bazar":      ("partial", "Search across 21 classifieds sites; watching listings needs the browser (OLX blocks engine requests)", {"tool": "bazar"}, "KM4"),
    # web
    "page":       ("ready", "PageLab from the page menu: tracking IDs (GA, GTM, Pixel, Metrika, AdSense) with pivots, contacts, profiles, domains, forms; Page tab", {"tab": "page"}, "KM4"),
    "timelab":    ("ready", "Wayback CDX (content changes by year), Arquivo.pt, archive.today; RDAP and crt.sh separately", {"tool": "timelab"}, "KM3"),
    "link":       ("ready", "Redirect chain, tracking parameters, time from X/Discord/TikTok/Instagram IDs", {"tool": "linkscope"}, "KM3"),
    "yourip":     ("ready", "Lead report: 9 keyless sources + 3 with a key, table and graph relations", {"tool": "ipscope"}, "KM3"),
    "traceroute": ("ready", "tracert with operator, AS, country and a route map in the hub", {"tool": "traceroute"}, "KM4"),
    "bezpiecznik": ("ready", "Domain look-alikes (typos, homoglyphs, TLDs) with DoH and the CERT Polska list", {"tool": "safecheck"}, "KM3"),
    "session":    ("ready", "Site cookies in the Browser tab (with consent)", {"tab": "browser"}, "KM3"),
    "pattern":    ("ready", "PESEL, NIP, REGON, ID cards, IBAN, cards, IMEI, VIN, GPS, crypto, MRZ - with checksums", {"tool": "patternlab"}, "KM3"),
    # companies
    "rejestrpl":  ("ready", "VAT white list (new Ministry of Finance API) and KRS extract: board, shareholders, accounts, relations", {"tool": "registrypl"}, "KM3"),
    "chainlab":   ("ready", "BTC/ETH validation, balance, transactions and flows (Blockstream, Blockscout)", {"tool": "chainlab"}, "KM3"),
    "corpscope":  ("ready", "GLEIF (LEI, parent companies), OpenSanctions with a key, links to registries", {"tool": "corpscope"}, "KM3"),
    # geo
    "geo":        ("ready", "DD/DMS/DM/UTM/geohash, Nominatim address, 9 maps; EXIF GPS in FileLab", {"tool": "geoconvert"}, "KM3"),
    "geoquery":   ("ready", "Overpass: OSM objects by tag within a radius, with distances", {"tool": "geoquery"}, "KM3"),
    "guardian":   ("partial", "Nearest emergency services, hospitals, AEDs, shelters (OSM); RCB alerts planned", {"tool": "guardian"}, "KM4"),
    "raylab":     ("ready", "Distances, bearings and intersections of sightlines with spread", {"tool": "raylab"}, "KM3"),
    "meridian":   ("plan", "Local GeoCLIP model run through the Runner", None, "KM5"),
    "radiolab":   ("ready", "BeaconDB (Wi-Fi and cells), OUI vendor, WiGLE/BTSearch links", {"tool": "eter"}, "KM3"),
    "spectrum":   ("ready", "Band allocation table (offline) with wavelength", {"tool": "spectrum"}, "KM3"),
    "sunlab":     ("ready", "Sun position, shadow, daily path, sunrise/sunset, Moon phase", {"tool": "gnomon"}, "KM3"),
    "tracklab":   ("ready", "Radar: aircraft (OpenSky) and earthquakes; AIS: ships with flag (flags of convenience), type and destination; all on a map", {"tool": "ais"}, "KM4"),
    # media
    "lab":        ("ready", "Signature, hashes, EXIF with GPS and serial numbers, XMP (AI markers), C2PA, PDF/Office", {"tool": "filelab"}, "KM3"),
    "videolab":   ("partial", "Video metadata via yt-dlp; frames and comments planned", {"tool": "videolab"}, "KM4"),
    "lenslab":    ("partial", "Links to 11 reverse image search engines; crop processing planned", {"tool": "lenslab"}, "KM4"),
    "audiolab":   ("plan", "Spectrogram and ENF through the Runner (ffmpeg, numpy)", None, "KM5"),
    "factlab":    ("ready", "12 fact-checking databases, warning about sanctioned media", {"tool": "factlab"}, "KM3"),
    # report
    "capture":    ("partial", "Context menu: viewport screenshot and page HTML as evidence; annotations planned", {"tab": "evidence"}, "KM4"),
    "report":     ("ready", "Case report MD + HTML: runs, findings, relations, evidence, timestamps, journal", {"tool": "report"}, "KM3"),
    "tablab":     ("ready", "Tab list with containers, saved as a note or evidence", {"tab": "browser"}, "KM3"),
    "caselab":    ("ready", "Case card and relation graph built from relations returned by tools", {"tab": "case"}, "KM3"),
    "dziennik":   ("ready", "LogVault: hash chain, export, verification; SHA-256 evidence; RFC 3161", {"tab": "log"}, "KM1"),
    # environment
    "profile":    ("partial", "IP address visible on every route (MyIP); browser parameters planned", {"tool": "myip"}, "KM4"),
    "persona":    ("partial", "LibreWolf containers per case (Browser tab)", {"tab": "browser"}, "KM4"),
    "bastion":    ("out", "Ad blocking is provided by LibreWolf (uBlock Origin)", None, "—"),
    "grimoire":   ("out", "Removing page elements is provided by uBlock Origin (element picker)", None, "—"),
    "deinstaller": ("out", "Not needed: LibreWolf has its own about:addons", None, "—"),
}

# English versions of the C.A.T. module descriptions (the source catalog is Polish)
DESC = {
    "search": "A phrase or selected text in many search engines.",
    "net": "Nicknames, profiles and online presence; Russian services and search by full Russian name (ФИО).",
    "perm": "Login and e-mail address variants.",
    "mailscope": "E-mail addresses: reputation, spam, breaches, online traces; addresses in a domain; a person's address from first and last name.",
    "stamp": "E-mail headers: server route, sender and their client, hidden timestamps, DKIM and ARC signatures, SPF, DMARC, signs of tampering, conversation threads.",
    "phonescope": "Phone numbers: country, type, original operator, notation variants, messengers, reviews from \"who called\" sites.",
    "translit": "Transliteration, spelling variants and repair of garbled text (Cyrillic in the wrong encoding).",
    "bazar": "Classifieds: one-off search and watching phrases and phone numbers on Polish (OLX, Allegro, Bazoš.pl, Vinted), Eastern (OLX.ua/kz/uz, Kufar) and international sites (Marktplaats, 2dehands, Bazoš, Kleinanzeigen); new listings since the last check, photos to LensLab, numbers to PhoneScope.",
    "page": "Toolbar popup, full version in a separate tab and an on-page panel: tables and export, contrast, list collection, Facebook, TLS certificate (DV/OV/EV), favicon search (Censys, ZoomEye, FOFA, urlscan.io, Shodan).",
    "timelab": "History of pages and domains: Wayback, archive.today, Arquivo.pt, Common Crawl, version comparison, RDAP, certificates, DNS, timeline; page change watching with notifications.",
    "link": "Internal and external links, shorteners and redirects; time encoded in URLs (Unix timestamps, X, TikTok, Instagram, Discord IDs, date in path); \"Time from ID\" section (link or post number to date).",
    "yourip": "Investigation from a lead on one screen (IPv4/v6, domain, e-mail, AS, pasted text): who, when, where, relations, risk; website, subdomains, Cloudflare, IDs with search for other domains sharing the same ID, URL breakdown, route; 56 selectable sources with keys; relation graph with relation types.",
    "traceroute": "Packet route to a domain or IP (Route section of the IPScope report): hops with operator (AS), router name and location on a map and in a table; location plausibility checked against response time.",
    "bezpiecznik": "Safety of pages, domains and e-mail addresses: phishing, malware, domain registration, mail, breaches; domain look-alikes (typos, similar characters, Cyrillic, other TLDs).",
    "session": "Cookies and site storage, analysis and export.",
    "pattern": "Patterns in pages and files: phones, PESEL, ID cards, MRZ, NIP, KRS, cards, IBAN, IMEI, VIN, GPS, names, seeds, links, cryptocurrencies - 18 categories.",
    "rejestrpl": "Polish registries: CEIDG, KRS, REGON and the VAT white list - search, extracts, entity card; public tenders - Atlas Przetargów, PrzetargHub, PrzetargPro, history of buyers and contractors.",
    "chainlab": "Cryptocurrency addresses: network detection with checksum validation, sanctions lists (OFAC, OpenSanctions), balance and activity, warnings about keys and recovery phrases.",
    "corpscope": "Companies, sanctions and PEPs, relations, EU public procurement: EU national registries, GLEIF, OpenSanctions, OpenCorporates, Companies House, LittleSis, OCCRP Aleph, TED.",
    "geo": "GPS coordinates, EXIF and map links.",
    "geoquery": "OpenStreetMap objects on a map: categories (including the Bellingcat set), distances from 1 m between shapes, Overpass queries; OpenStreetMap or Esri (satellite) base map, Street View next to results; kilometre posts, level crossings, property prices (RCN); terrain changes - Sentinel-2 imagery from two dates.",
    "guardian": "Safety at your location: air threats, RCB and IMGW alerts, nearest shelters, police, hospitals, AEDs, crime in the county, survival guide.",
    "raylab": "Photo geolocation: aligned pairs and angular points, EXIF, distortion, error ellipse and field of view, Street View and Panoramax, visibility on a terrain model, photographer's floor.",
    "meridian": "Local photo location estimate without uploading it: GeoCLIP, optionally StreetCLIP and a vision model (Ollama); hypotheses with an uncertainty radius, offline map, EXIF, text reading (OCR), export.",
    "radiolab": "Location from Wi-Fi BSSIDs and base stations: BeaconDB, WiGLE, OpenCelliD (also offline), scanner CSV, map.",
    "spectrum": "Radio frequency: service, user and operator, channel, modulation, power, monitoring status; approximate transmitter distance from signal level.",
    "sunlab": "Sun, Moon and shadows: position on a map, Moon phase, shadow measurement in a photo, time and date the photo was taken.",
    "tracklab": "Live map with expandable layers: ships (AIS), aircraft (ADS-B), satellites, public transport in six cities, trains, APRS, radiosondes, earthquakes and natural events.",
    "lab": "File metadata, EXIF, images and C2PA.",
    "videolab": "Video analysis: publication, comments, file, frames, report of inconsistencies.",
    "lenslab": "Reverse image search: crops, mirroring, text blurring, EXIF, check register, 19 search engines in sets, findings journal; flows from VideoLab, DEMON II and RayLab.",
    "audiolab": "Recordings: metadata, spectrogram, traces of cuts and splices, ENF with a reference, local Whisper transcription.",
    "factlab": "Verification and disinformation: fact-checking databases, fake media sites, media banned from broadcasting in the EU (flagged on visit), weather at the place and day of an event.",
    "capture": "Page screenshots, annotations and export.",
    "report": "Notes from results, web pages and TXT, CSV, DOCX files; merging into a single DOCX, TXT, CSV file.",
    "tablab": "All tabs in one list: dated groups with descriptions, export of links, HTML, CSV; suspending unused tabs.",
    "caselab": "A case as an icon board: people, numbers, wallets, files and places joined by labelled lines; analysis menu from modules, timeline, export and report.",
    "dziennik": "Activity log of all modules with a hash chain, evidence files, RFC 3161 and OpenTimestamps timestamps.",
    "profile": "Browser parameters and public IP address.",
    "persona": "Separate Brave profiles and persona settings.",
    "bastion": "Ad and tracker blocking (lists: world, Poland, Russia, Ukraine), allow-listed sites; cookie consent dialogs hidden immediately or closed with accept or reject, click log.",
    "grimoire": "Crosshair under the icon: removing page elements once or permanently; user scripts (.user.js) with an editor and updates; OSINT shortcuts on the page.",
    "deinstaller": "Select and uninstall extensions from this profile.",
    "external": "Catalog of external services: GeoINT and social media in Brave tabs.",
}
NAMES = {"lab": "FileLab – DEMON II"}
GROUPS = {
    "ludzie": ("people", "Search and people", "phrases, nicknames, logins, e-mail addresses, phones, classifieds, transliteration"),
    "www": ("web", "Pages, domains and infrastructure", "page content and links, domains, IP addresses, safety, cookies, patterns"),
    "firmy": ("companies", "Companies and registries", "Polish and foreign registries, sanctions, public procurement"),
    "geo": ("geo", "Geolocation and maps", "coordinates, OSM objects, sun and shadows, sightlines, live traffic"),
    "media": ("media", "Files, photos, video and verification", "metadata, image and recording analysis, fact-checking and disinformation"),
    "raport": ("report", "Documentation and report", "page screenshots, notes, tabs"),
    "srodowisko": ("environment", "Privacy and work environment", "profiles, personas, browser footprint, ad blocking, user scripts"),
}
GROUP_DEFAULT_KM = {"people": "KM3", "web": "KM3", "companies": "KM3", "geo": "KM4", "media": "KM4", "report": "KM3", "environment": "KM4"}
EXTRA = [  # new in AKITA, no C.A.T. counterpart
    {"key": "runner", "label": "Runner", "name": "AKITA Runner", "group": "akita",
     "description": "Allow-listed external tools: pinned repositories, venv, Job Object, direct/proxy/Tor routes, result saved as evidence.",
     "status": "ready", "akita": "Tools tab", "open": {"tab": "tools"}, "km": "KM1"},
    {"key": "collectors", "label": "gfxmz collectors", "name": "Nitter, Telegram, SLR", "group": "akita",
     "description": "nitter-scraper, telegram-scraper (full history, snowball sampling, network analysis), slr-scripts (Open Access, metadata, citations).",
     "status": "ready", "akita": "7 tools in the Runner", "open": {"tab": "tools"}, "km": "KM1"},
    {"key": "services", "label": "Services", "name": "External services catalog", "group": "akita",
     "description": "219 OSINT services from the C.A.T. catalog (maps, registries, media, archives) with search.", "status": "ready",
     "akita": "Services tab", "open": {"tab": "services"}, "km": "KM3"},
    {"key": "watches", "label": "Watches", "name": "Background tool watches", "group": "akita",
     "description": "Any tool run periodically; new result rows go to the case journal and a notification.", "status": "ready",
     "akita": "Tools tab → Watch", "open": {"tab": "tools"}, "km": "KM4"},
    {"key": "map", "label": "Result map", "name": "Map in the hub", "group": "akita",
     "description": "Results with coordinates (Radar, Traceroute, GeoQuery, Guardian, Eter, GeoConvert) on a greyscale map.", "status": "ready",
     "akita": "\"Map\" button next to a result", "open": {"tab": "tools"}, "km": "KM4"},
    {"key": "console", "label": "Console", "name": "AKITA Console", "group": "akita",
     "description": "Engine commands in the hub and in the terminal (akita shell).", "status": "ready", "akita": "Console tab",
     "open": {"tab": "console"}, "km": "KM1"},
]


def main() -> None:
    txt = SRC.read_text(encoding="utf-8")
    mods = json.loads(re.search(r"CAT_MODULES=(\[.*?\]);", txt, re.S).group(1))
    src_groups = json.loads(re.search(r"CAT_GROUPS=(\[.*?\]);", txt, re.S).group(1))
    out = []
    for m in mods:
        g = GROUPS.get(m.get("group", ""), ("other",))[0]
        st, note, opn, km = AKITA.get(m["key"], ("plan", "To be ported", None, GROUP_DEFAULT_KM.get(g, "KM4")))
        out.append({"key": m["key"], "label": m["label"], "name": NAMES.get(m["key"], m["name"]), "group": g,
                    "description": DESC.get(m["key"], m["description"]), "folder": m["folder"], "status": st, "akita": note,
                    "open": opn, "km": km})
    groups = [{"key": "akita", "label": "New in AKITA", "hint": "engine, Runner, collectors, console"}] + \
             [{"key": GROUPS[g["key"]][0], "label": GROUPS[g["key"]][1], "hint": GROUPS[g["key"]][2]} for g in src_groups] + \
             [{"key": "other", "label": "Other", "hint": "services catalog, profile tools"}]
    data = {"source": "C.A.T. 8.73.0 module-catalog.js", "groups": groups, "modules": EXTRA + out}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUT, Counter(x["status"] for x in data["modules"]))


if __name__ == "__main__":
    main()
