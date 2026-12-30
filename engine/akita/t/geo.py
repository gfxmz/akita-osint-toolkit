"""Grupa „Geolokalizacja i otoczenie”: GeoConvert, GeoQuery, Gnomon, Eter, Radar, Spectrum, Guardian, RayLab."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone

from .kit import get_json, q, request

OVERPASS = "https://overpass-api.de/api/interpreter"
BOT_UA = "AKITA/0.1 (OSINT toolkit; +https://github.com/gfxmz)"


# ------------------------------------------------------------------ współrzędne
def parse_coords(s: str) -> tuple[float, float]:
    s = s.strip().replace("′", "'").replace("″", '"').replace(",", " ") if not re.fullmatch(r"\s*-?\d+\.\d+\s*,\s*-?\d+\.\d+\s*", s) else s.replace(",", " ")
    nums = re.findall(r"-?\d+(?:\.\d+)?", s)
    hemis = re.findall(r"[NSEWnsew]", s)
    if len(nums) == 2:
        lat, lon = float(nums[0]), float(nums[1])
    elif len(nums) == 4:
        lat = float(nums[0]) + float(nums[1]) / 60; lon = float(nums[2]) + float(nums[3]) / 60
    elif len(nums) >= 6:
        lat = float(nums[0]) + float(nums[1]) / 60 + float(nums[2]) / 3600
        lon = float(nums[3]) + float(nums[4]) / 60 + float(nums[5]) / 3600
    else:
        g = s.strip().lower()
        if re.fullmatch(r"[0-9bcdefghjkmnpqrstuvwxyz]{4,12}", g):
            return geohash_decode(g)
        raise ValueError("Nie rozpoznano współrzędnych (DD, DMS, DM lub geohash)")
    if len(hemis) >= 2:
        if hemis[0].upper() == "S": lat = -abs(lat)
        if hemis[1].upper() == "W": lon = -abs(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Współrzędne poza zakresem")
    return lat, lon


GH = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash(lat, lon, n=9):
    la, lo, out, bit, ch, even = [-90, 90], [-180, 180], "", 0, 0, True
    while len(out) < n:
        r, v = (lo, lon) if even else (la, lat)
        mid = (r[0] + r[1]) / 2
        if v > mid: ch |= 1 << (4 - bit); r[0] = mid
        else: r[1] = mid
        even = not even; bit += 1
        if bit == 5: out += GH[ch]; bit = ch = 0
    return out


def geohash_decode(g):
    la, lo, even = [-90, 90], [-180, 180], True
    for c in g:
        v = GH.index(c)
        for i in range(4, -1, -1):
            r = lo if even else la
            mid = (r[0] + r[1]) / 2
            if (v >> i) & 1: r[0] = mid
            else: r[1] = mid
            even = not even
    return (la[0] + la[1]) / 2, (lo[0] + lo[1]) / 2


def dms(v, pos, neg):
    h = pos if v >= 0 else neg; v = abs(v)
    d = int(v); m = int((v - d) * 60); s = (v - d - m / 60) * 3600
    return f"{d}°{m:02d}'{s:05.2f}\"{h}"


def utm(lat, lon):
    zone = int((lon + 180) / 6) + 1
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    phi, lam = math.radians(lat), math.radians(lon)
    lam0 = math.radians((zone - 1) * 6 - 180 + 3)
    N = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
    T = math.tan(phi) ** 2; C = ep2 * math.cos(phi) ** 2; A = math.cos(phi) * (lam - lam0)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi) - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    x = k0 * N * (A + (1 - T + C) * A ** 3 / 6 + (5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * A ** 5 / 120) + 500000
    y = k0 * (M + N * math.tan(phi) * (A ** 2 / 2 + (5 - T + 9 * C + 4 * C ** 2) * A ** 4 / 24 + (61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * A ** 6 / 720))
    if lat < 0: y += 10000000
    band = "CDEFGHJKLMNPQRSTUVWXX"[int((lat + 80) / 8)] if -80 <= lat <= 84 else "?"
    return f"{zone}{band} {x:.0f}E {y:.0f}N"


def map_links(lat, lon):
    return [("OpenStreetMap", f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"),
            ("Google Maps", f"https://www.google.com/maps?q={lat},{lon}"), ("Google Street View", f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat},{lon}"),
            ("Bing Maps", f"https://www.bing.com/maps?cp={lat}~{lon}&lvl=17"), ("Mapillary", f"https://www.mapillary.com/app/?lat={lat}&lng={lon}&z=17"),
            ("Geoportal.gov.pl", f"https://mapy.geoportal.gov.pl/imap/Imgp_2.html?locale=pl&gui=new&sessionID=&bbox={lon-0.005},{lat-0.003},{lon+0.005},{lat+0.003}"),
            ("Sentinel Hub EO Browser", f"https://apps.sentinel-hub.com/eo-browser/?zoom=15&lat={lat}&lng={lon}"),
            ("SunCalc", f"https://www.suncalc.org/#/{lat},{lon},17/"), ("Wikimapia", f"https://wikimapia.org/#lat={lat}&lon={lon}&z=17")]


def geoconvert(wspolrzedne: str) -> dict:
    lat, lon = parse_coords(wspolrzedne)
    rows = [{"format": "DD", "wartość": f"{lat:.6f}, {lon:.6f}", "współrzędne": f"{lat:.6f}, {lon:.6f}"}, {"format": "DMS", "wartość": f"{dms(lat, 'N', 'S')} {dms(lon, 'E', 'W')}"},
            {"format": "DM", "wartość": f"{int(abs(lat))}°{(abs(lat) % 1) * 60:.4f}'{'N' if lat >= 0 else 'S'} {int(abs(lon))}°{(abs(lon) % 1) * 60:.4f}'{'E' if lon >= 0 else 'W'}"},
            {"format": "UTM (WGS84)", "wartość": utm(lat, lon)}, {"format": "geohash", "wartość": geohash(lat, lon)},
            {"format": "Plus Code (przybliżony link)", "wartość": f"https://plus.codes/{lat:.6f},{lon:.6f}"}]
    try:
        d = get_json(f"https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat={lat}&lon={lon}&zoom=18", headers={"Accept-Language": "pl", "User-Agent": BOT_UA}, timeout=20)
        if d and d.get("display_name"):
            rows.append({"format": "adres (Nominatim)", "wartość": d["display_name"]})
    except Exception:
        pass
    rows += [{"format": n, "wartość": u} for n, u in map_links(lat, lon)]
    return {"szerokość": round(lat, 6), "długość": round(lon, 6), "wyniki": rows}


# ------------------------------------------------------------------ Overpass
def _overpass(query: str) -> list:
    st, _, body = request(OVERPASS, "POST", data=("data=" + q(query)).encode(), headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json", "User-Agent": BOT_UA}, timeout=90, limit=30_000_000)
    if st != 200:
        raise RuntimeError(f"Overpass HTTP {st}")
    import json
    return json.loads(body).get("elements", [])


def _dist(a, b, c, d):
    R = 6371000.0
    p1, p2 = math.radians(a), math.radians(c)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def _elements(els, lat, lon):
    rows = []
    for e in els:
        la = e.get("lat") or (e.get("center") or {}).get("lat"); lo = e.get("lon") or (e.get("center") or {}).get("lon")
        if la is None: continue
        t = e.get("tags") or {}
        rows.append({"nazwa": t.get("name", ""), "rodzaj": ", ".join(f"{k}={v}" for k, v in t.items() if k in ("amenity", "shop", "tourism", "building", "emergency", "man_made", "office", "leisure", "highway", "railway"))[:120],
                     "odległość [m]": round(_dist(lat, lon, la, lo)), "adres": " ".join(filter(None, [t.get("addr:street"), t.get("addr:housenumber"), t.get("addr:city")])),
                     "współrzędne": f"{la:.6f}, {lo:.6f}", "osm": f"https://www.openstreetmap.org/{e['type']}/{e['id']}"})
    return sorted(rows, key=lambda r: r["odległość [m]"])


def geoquery(wspolrzedne: str, tagi: str = "amenity", promien: str = "300") -> dict:
    lat, lon = parse_coords(wspolrzedne)
    r = min(int(promien), 5000)
    filt = "".join(f'["{k}"="{v}"]' if v else f'["{k}"]' for k, _, v in (t.strip().partition("=") for t in tagi.split(";") if t.strip()))
    if not re.fullmatch(r'(\["[\w:]+"(="[^"\]]*")?\])+', filt):
        raise ValueError("Niepoprawne tagi (np. amenity=cafe;cuisine=pizza)")
    els = _overpass(f"[out:json][timeout:60];nwr{filt}(around:{r},{lat},{lon});out center 300;")
    rows = _elements(els, lat, lon)
    return {"środek": f"{lat:.6f}, {lon:.6f}", "promień [m]": r, "filtr": filt, "obiektów": len(rows), "wyniki": rows}


GUARD = {"policja": 'amenity=police', "szpital": 'amenity=hospital', "SOR / pogotowie": 'emergency=ambulance_station', "straż pożarna": 'amenity=fire_station',
         "AED (defibrylator)": 'emergency=defibrillator', "schron / ukrycie": 'amenity=shelter', "apteka": 'amenity=pharmacy', "ambasada": 'office=diplomatic'}


def guardian(wspolrzedne: str, promien: str = "2000") -> dict:
    lat, lon = parse_coords(wspolrzedne)
    r = min(int(promien), 10000)
    parts = "".join(f'nwr["{k}"="{v}"](around:{r},{lat},{lon});' for k, _, v in (x.partition("=") for x in GUARD.values()))
    els = _overpass(f"[out:json][timeout:60];({parts});out center 400;")
    rows = _elements(els, lat, lon)
    for r_ in rows:
        for lab, tag in GUARD.items():
            if tag in r_["rodzaj"]:
                r_["kategoria"] = lab
    counts = {}
    for r_ in rows:
        counts[r_.get("kategoria", "inne")] = counts.get(r_.get("kategoria", "inne"), 0) + 1
    nearest = {}
    for r_ in rows:
        nearest.setdefault(r_.get("kategoria", "inne"), r_)
    summ = {f"najbliższe: {k}": f"{v['nazwa'] or '(bez nazwy)'} — {v['odległość [m]']} m" for k, v in nearest.items()}
    return {"środek": f"{lat:.6f}, {lon:.6f}", "promień [m]": r, **summ, "wyniki": rows}


# ------------------------------------------------------------------ Gnomon: słońce i księżyc
def sun_position(lat, lon, dt: datetime):
    d = (dt - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400
    g = math.radians((357.529 + 0.98560028 * d) % 360)
    qq = (280.459 + 0.98564736 * d) % 360
    L = math.radians((qq + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)) % 360)
    e = math.radians(23.439 - 0.00000036 * d)
    ra = math.atan2(math.cos(e) * math.sin(L), math.cos(L)); dec = math.asin(math.sin(e) * math.sin(L))
    gmst = (18.697374558 + 24.06570982441908 * d) % 24
    ha = math.radians((gmst * 15 + lon) % 360) - ra
    la = math.radians(lat)
    alt = math.asin(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha))
    az = math.atan2(-math.sin(ha), math.tan(dec) * math.cos(la) - math.sin(la) * math.cos(ha))
    return math.degrees(alt), (math.degrees(az) + 360) % 360


def moon_phase(dt: datetime):
    days = (dt - datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)).total_seconds() / 86400
    age = days % 29.530588853
    names = ["nów", "przybywający sierp", "pierwsza kwadra", "przybywający garb", "pełnia", "ubywający garb", "ostatnia kwadra", "ubywający sierp"]
    return age, names[int((age / 29.530588853) * 8 + 0.5) % 8], (1 - math.cos(2 * math.pi * age / 29.530588853)) / 2


def gnomon(wspolrzedne: str, czas: str = "", wysokosc_obiektu: str = "") -> dict:
    lat, lon = parse_coords(wspolrzedne)
    dt = datetime.fromisoformat(czas.replace("Z", "+00:00")) if czas else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    alt, az = sun_position(lat, lon, dt.astimezone(timezone.utc))
    age, phase, illum = moon_phase(dt.astimezone(timezone.utc))
    summ = {"czas (UTC)": dt.astimezone(timezone.utc).isoformat(), "wysokość Słońca [°]": round(alt, 2), "azymut Słońca [°]": round(az, 2),
            "kierunek cienia [°]": round((az + 180) % 360, 2), "faza Księżyca": f"{phase} ({age:.1f} d, oświetlenie {illum * 100:.0f}%)"}
    if alt > 0:
        summ["długość cienia / wysokość obiektu"] = round(1 / math.tan(math.radians(alt)), 3)
        if wysokosc_obiektu:
            summ["długość cienia [m]"] = round(float(wysokosc_obiektu) / math.tan(math.radians(alt)), 2)
    rows = []
    day = dt.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    for m in range(0, 24 * 60, 30):
        t = day.timestamp() + m * 60
        a, z = sun_position(lat, lon, datetime.fromtimestamp(t, timezone.utc))
        if a > -6:
            rows.append({"czas UTC": datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M"), "wysokość [°]": round(a, 1), "azymut [°]": round(z, 1),
                         "cień [°]": round((z + 180) % 360, 1), "cień / wysokość": round(1 / math.tan(math.radians(a)), 2) if a > 1 else ""})
    try:
        d = get_json(f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&date={dt.date()}&formatted=0", timeout=15)
        r = (d or {}).get("results") or {}
        summ.update({"wschód (UTC)": r.get("sunrise"), "zachód (UTC)": r.get("sunset"), "złota godzina od (UTC)": r.get("civil_twilight_end")})
    except Exception:
        pass
    return {**{k: v for k, v in summ.items() if v is not None}, "wyniki": rows}


# ------------------------------------------------------------------ Eter: Wi‑Fi / GSM
def oui_vendor(mac: str) -> str:
    try:
        st, _, body = request("https://api.macvendors.com/" + q(mac[:8]), timeout=10, limit=4096)
        return body.decode("utf-8", "replace").strip() if st == 200 else "nieznany (MAC losowy lub brak w bazie)"
    except Exception:
        return "nieznany (MAC losowy lub brak w bazie)"


def eter(bssid: str = "", mcc: str = "", mnc: str = "", lac: str = "", cid: str = "") -> dict:
    body = {}
    if bssid:
        body["wifiAccessPoints"] = [{"macAddress": b.strip()} for b in re.split(r"[,\s;]+", bssid) if b.strip()]
        if len(body["wifiAccessPoints"]) == 1:
            body["wifiAccessPoints"].append({"macAddress": "00:00:00:00:00:00"})
    if cid:
        body["cellTowers"] = [{"radioType": "lte" if int(cid) > 65535 else "gsm", "mobileCountryCode": int(mcc or 260), "mobileNetworkCode": int(mnc or 1),
                               "locationAreaCode": int(lac or 0), "cellId": int(cid)}]
    if not body:
        raise ValueError("Podaj BSSID (MAC) albo parametry komórki (mcc, mnc, lac, cid)")
    body["considerIp"] = False
    rows = []
    for name, url in (("BeaconDB", "https://api.beacondb.net/v1/geolocate"),):
        try:
            d = get_json(url, data=body, timeout=30)
            loc = (d or {}).get("location")
            if loc:
                rows.append({"źródło": name, "wynik": f"{loc['lat']:.6f}, {loc['lng']:.6f}", "dokładność [m]": d.get("accuracy"),
                             "mapa": f"https://www.openstreetmap.org/?mlat={loc['lat']}&mlon={loc['lng']}#map=16/{loc['lat']}/{loc['lng']}", "współrzędne": f"{loc['lat']:.6f}, {loc['lng']:.6f}"})
            else:
                rows.append({"źródło": name, "wynik": "brak w bazie", "dokładność [m]": "", "mapa": ""})
        except Exception as e:
            rows.append({"źródło": name, "wynik": "brak w bazie" if "404" in str(e) else f"błąd: {str(e)[:150]}", "dokładność [m]": "", "mapa": ""})
    for n, u in (("WiGLE (wymaga konta)", f"https://wigle.net/search?netid={q(bssid)}"), ("BTSearch (stacje bazowe PL)", "https://beta.btsearch.pl/"),
                 ("CellMapper", "https://www.cellmapper.net/map"), ("UKE — pozwolenia radiowe", "https://si2pem.gov.pl/")):
        rows.append({"źródło": n, "wynik": "odnośnik", "dokładność [m]": "", "mapa": u})
    if bssid:
        for b in body["wifiAccessPoints"]:
            if b["macAddress"] != "00:00:00:00:00:00":
                rows.append({"źródło": "OUI (producent)", "wynik": f"{b['macAddress']}: {oui_vendor(b['macAddress'])}", "dokładność [m]": "", "mapa": ""})
    return {"wyniki": rows}


# ------------------------------------------------------------------ Radar: lotnictwo i zdarzenia
def radar(wspolrzedne: str, promien_km: str = "50") -> dict:
    lat, lon = parse_coords(wspolrzedne)
    r = float(promien_km); dlat = r / 111.0; dlon = r / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    rows = []
    try:
        d = get_json(f"https://opensky-network.org/api/states/all?lamin={lat-dlat}&lomin={lon-dlon}&lamax={lat+dlat}&lomax={lon+dlon}", timeout=30)
        for s in (d or {}).get("states") or []:
            if s[6] is None: continue
            rows.append({"typ": "statek powietrzny", "identyfikator": (s[1] or "").strip() or s[0], "szczegóły": f"ICAO {s[0]}, kraj {s[2]}, wys. {s[7] or s[13] or '?'} m, prędkość {round((s[9] or 0) * 3.6)} km/h, kurs {s[10]}",
                         "odległość [km]": round(_dist(lat, lon, s[6], s[5]) / 1000, 1), "czas": datetime.fromtimestamp(s[4] or 0, timezone.utc).isoformat(),
                         "link": f"https://globe.adsbexchange.com/?icao={s[0]}", "współrzędne": f"{s[6]:.4f}, {s[5]:.4f}"})
    except Exception as e:
        rows.append({"typ": "OpenSky", "identyfikator": "błąd", "szczegóły": str(e)[:200], "odległość [km]": "", "czas": "", "link": ""})
    try:
        d = get_json(f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude={lat}&longitude={lon}&maxradiuskm={max(r, 300)}&limit=20&orderby=time", timeout=30)
        for f in (d or {}).get("features") or []:
            p = f["properties"]; c = f["geometry"]["coordinates"]
            rows.append({"typ": "trzęsienie ziemi", "identyfikator": f"M{p.get('mag')}", "szczegóły": p.get("place"), "odległość [km]": round(_dist(lat, lon, c[1], c[0]) / 1000, 1),
                         "czas": datetime.fromtimestamp(p["time"] / 1000, timezone.utc).isoformat(), "link": p.get("url"), "współrzędne": f"{c[1]:.4f}, {c[0]:.4f}"})
    except Exception:
        pass
    for n, u in (("ADS-B Exchange", f"https://globe.adsbexchange.com/?lat={lat}&lon={lon}&zoom=9"), ("MarineTraffic", f"https://www.marinetraffic.com/en/ais/home/centerx:{lon}/centery:{lat}/zoom:10"),
                 ("NASA FIRMS (pożary)", f"https://firms.modaps.eosdis.nasa.gov/map/#d:24hrs;@{lon},{lat},9z"), ("Liveuamap", "https://liveuamap.com/"),
                 ("Blitzortung (wyładowania)", f"https://map.blitzortung.org/#8/{lat}/{lon}")):
        rows.append({"typ": "odnośnik", "identyfikator": n, "szczegóły": "", "odległość [km]": "", "czas": "", "link": u})
    return {"środek": f"{lat:.6f}, {lon:.6f}", "promień [km]": r, "statków powietrznych": sum(1 for x in rows if x["typ"] == "statek powietrzny"), "wyniki": rows}


# ------------------------------------------------------------------ Spectrum (offline)
BANDS = [(0.1485, 0.2835, "LW — radiofonia AM długofalowa (np. Polskie Radio 225 kHz)"), (0.5265, 1.6065, "MW — radiofonia AM średniofalowa"),
         (1.81, 2.0, "160 m — krótkofalowcy"), (3.5, 3.8, "80 m — krótkofalowcy"), (4.75, 5.06, "60 m — radiofonia tropikalna / nadajniki numeryczne"),
         (7.0, 7.2, "40 m — krótkofalowcy"), (8.815, 9.04, "lotnicze HF (VOLMET, OCEANIC)"), (11.175, 11.175, "HFGCS — wojsko USA"),
         (14.0, 14.35, "20 m — krótkofalowcy"), (26.96, 27.41, "CB radio (PL: kanały 1–40)"), (50, 52, "6 m — krótkofalowcy"),
         (87.5, 108, "UKF FM — radiofonia"), (108, 117.975, "lotnicze radionawigacja (VOR/ILS)"), (118, 137, "lotnictwo — łączność AM"),
         (137, 138, "satelity meteo NOAA/Meteor (APT/LRPT)"), (144, 146, "2 m — krótkofalowcy"), (146, 174, "służby (PMR zawodowe), kolej PKP 150 MHz"),
         (156, 162.025, "VHF morskie (kanał 16: 156.8)"), (161.975, 162.025, "AIS — statki"), (174, 230, "DAB+ (radio cyfrowe)"),
         (380, 400, "TETRA / służby bezpieczeństwa"), (406, 406.1, "COSPAS-SARSAT — radiopławy ratunkowe"), (430, 440, "70 cm — krótkofalowcy"),
         (433.05, 434.79, "ISM 433 MHz — piloty, czujniki, LoRa"), (446.0, 446.2, "PMR446 — krótkofalówki bez licencji"),
         (470, 694, "DVB-T2 — telewizja naziemna"), (703, 788, "LTE/5G pasmo 28 (700 MHz)"), (863, 870, "ISM 868 MHz — LoRaWAN, alarmy"),
         (880, 960, "GSM/LTE 900"), (1030, 1030, "radar wtórny — zapytanie"), (1090, 1090, "ADS-B / Mode S — samoloty"),
         (1164, 1300, "GNSS L5/L2/E5 (GPS, Galileo)"), (1525, 1559, "Inmarsat / łączność satelitarna"), (1559, 1610, "GNSS L1 (GPS, Galileo, GLONASS) — zakłócanie!"),
         (1710, 1880, "GSM/LTE 1800"), (1920, 2170, "UMTS/LTE 2100"), (2400, 2483.5, "Wi‑Fi 2.4 GHz, Bluetooth, drony"),
         (2500, 2690, "LTE 2600"), (3400, 3800, "5G NR (n78)"), (5150, 5875, "Wi‑Fi 5 GHz, drony (5.8 GHz FPV)"), (5925, 7125, "Wi‑Fi 6E")]


def spectrum(czestotliwosc: str) -> dict:
    m = re.fullmatch(r"\s*([\d.,]+)\s*(hz|khz|mhz|ghz)?\s*", czestotliwosc.lower())
    if not m:
        raise ValueError("Podaj częstotliwość, np. 1090 MHz, 433.92, 7.1 MHz")
    v = float(m.group(1).replace(",", ".")); unit = m.group(2) or "mhz"
    mhz = v * {"hz": 1e-6, "khz": 1e-3, "mhz": 1, "ghz": 1e3}[unit]
    rows = [{"pasmo [MHz]": f"{a}–{b}", "przeznaczenie": d} for a, b, d in BANDS if a - 0.0005 <= mhz <= b + 0.0005]
    near = sorted(BANDS, key=lambda x: min(abs(mhz - x[0]), abs(mhz - x[1])))[:3]
    rows += [{"pasmo [MHz]": f"{a}–{b}", "przeznaczenie": "w pobliżu: " + d} for a, b, d in near if not (a <= mhz <= b)]
    rows += [{"pasmo [MHz]": "odnośnik", "przeznaczenie": u} for u in ("https://www.uke.gov.pl/akty-prawne/kpuc (Krajowa Tablica Przeznaczeń Częstotliwości)",
                                                                     "https://www.sigidwiki.com/ (rozpoznawanie sygnałów)", "http://websdr.org/ (odbiorniki WebSDR)")]
    return {"częstotliwość [MHz]": round(mhz, 6), "długość fali [m]": round(299.792458 / mhz, 4) if mhz else "", "wyniki": rows}


# ------------------------------------------------------------------ RayLab: namiary i triangulacja
def _dest(lat, lon, brg, km):
    R = 6371.0; d = km / R; b = math.radians(brg); p = math.radians(lat); l = math.radians(lon)
    p2 = math.asin(math.sin(p) * math.cos(d) + math.cos(p) * math.sin(d) * math.cos(b))
    l2 = l + math.atan2(math.sin(b) * math.sin(d) * math.cos(p), math.cos(d) - math.sin(p) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def _bearing(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c); dl = math.radians(d - b)
    return (math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360


def _intersect(p1, b1, p2, b2):
    """Przecięcie dwóch namiarów (sferycznie, Chris Veness)."""
    f1, l1, f2, l2 = map(math.radians, (p1[0], p1[1], p2[0], p2[1]))
    t13, t23 = math.radians(b1), math.radians(b2)
    d12 = 2 * math.asin(math.sqrt(math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin((l2 - l1) / 2) ** 2))
    if d12 == 0: return None
    ta = math.acos(max(-1, min(1, (math.sin(f2) - math.sin(f1) * math.cos(d12)) / (math.sin(d12) * math.cos(f1)))))
    tb = math.acos(max(-1, min(1, (math.sin(f1) - math.sin(f2) * math.cos(d12)) / (math.sin(d12) * math.cos(f2)))))
    t12, t21 = (ta, 2 * math.pi - tb) if math.sin(l2 - l1) > 0 else (2 * math.pi - ta, tb)
    a1 = (t13 - t12 + math.pi) % (2 * math.pi) - math.pi; a2 = (t21 - t23 + math.pi) % (2 * math.pi) - math.pi
    if math.sin(a1) == 0 and math.sin(a2) == 0: return None
    if math.sin(a1) * math.sin(a2) < 0: return None
    a3 = math.acos(-math.cos(a1) * math.cos(a2) + math.sin(a1) * math.sin(a2) * math.cos(d12))
    d13 = math.atan2(math.sin(d12) * math.sin(a1) * math.sin(a2), math.cos(a2) + math.cos(a1) * math.cos(a3))
    f3 = math.asin(math.sin(f1) * math.cos(d13) + math.cos(f1) * math.sin(d13) * math.cos(t13))
    l3 = l1 + math.atan2(math.sin(t13) * math.sin(d13) * math.cos(f1), math.cos(d13) - math.sin(f1) * math.sin(f3))
    return math.degrees(f3), (math.degrees(l3) + 540) % 360 - 180


def raylab(punkty: str) -> dict:
    """Wiersze: `lat, lon` (punkt) albo `lat, lon @ namiar` (obserwacja z azymutem). Separator: `;` lub nowa linia."""
    obs, pts = [], []
    for line in re.split(r"[;\n]+", punkty):
        if not line.strip(): continue
        c, _, b = line.partition("@")
        p = parse_coords(c)
        (obs.append((p, float(b))) if b.strip() else pts.append(p))
    rows = []
    allp = pts + [o[0] for o in obs]
    for i in range(len(allp) - 1):
        a, b = allp[i], allp[i + 1]
        rows.append({"element": f"odcinek {i + 1}→{i + 2}", "wynik": f"{_dist(*a, *b) / 1000:.3f} km, azymut {_bearing(*a, *b):.1f}°", "mapa": ""})
    xs = []
    for i in range(len(obs)):
        for j in range(i + 1, len(obs)):
            x = _intersect(obs[i][0], obs[i][1], obs[j][0], obs[j][1])
            if x:
                xs.append(x)
                rows.append({"element": f"przecięcie namiarów {i + 1}×{j + 1}", "wynik": f"{x[0]:.6f}, {x[1]:.6f}",
                             "mapa": f"https://www.openstreetmap.org/?mlat={x[0]}&mlon={x[1]}#map=15/{x[0]}/{x[1]}"})
            else:
                rows.append({"element": f"przecięcie namiarów {i + 1}×{j + 1}", "wynik": "namiary się nie przecinają", "mapa": ""})
    for i, (p, b) in enumerate(obs):
        e = _dest(*p, b, 10)
        rows.append({"element": f"namiar {i + 1}: punkt 10 km", "wynik": f"{e[0]:.6f}, {e[1]:.6f}", "mapa": ""})
    summ = {"punktów": len(pts), "namiarów": len(obs)}
    if xs:
        cl, cn = sum(x[0] for x in xs) / len(xs), sum(x[1] for x in xs) / len(xs)
        summ["szacowane położenie"] = f"{cl:.6f}, {cn:.6f}"
        if len(xs) > 1:
            summ["rozrzut przecięć [m]"] = round(max(_dist(cl, cn, *x) for x in xs))
    if not rows:
        raise ValueError("Podaj co najmniej dwa punkty lub dwa namiary")
    return {**summ, "wyniki": rows}


# ------------------------------------------------------------------ AIS: statki (Digitraffic bez klucza, aisstream.io z kluczem)
MID = {"201": "Albania", "205": "Belgia", "209": "Cypr", "210": "Cypr", "211": "Niemcy", "212": "Cypr", "218": "Niemcy", "219": "Dania", "220": "Dania",
       "224": "Hiszpania", "225": "Hiszpania", "226": "Francja", "227": "Francja", "228": "Francja", "229": "Malta", "230": "Finlandia", "231": "Wyspy Owcze",
       "232": "Wielka Brytania", "233": "Wielka Brytania", "234": "Wielka Brytania", "235": "Wielka Brytania", "236": "Gibraltar", "237": "Grecja", "238": "Chorwacja",
       "239": "Grecja", "240": "Grecja", "241": "Grecja", "244": "Holandia", "245": "Holandia", "246": "Holandia", "247": "Włochy", "248": "Malta", "249": "Malta",
       "250": "Irlandia", "251": "Islandia", "255": "Madera (Portugalia)", "256": "Malta", "257": "Norwegia", "258": "Norwegia", "259": "Norwegia", "261": "Polska",
       "263": "Portugalia", "265": "Szwecja", "266": "Szwecja", "271": "Turcja", "272": "Ukraina", "273": "Rosja", "275": "Łotwa", "276": "Estonia", "277": "Litwa",
       "305": "Antigua i Barbuda", "312": "Belize", "314": "Barbados", "341": "Saint Kitts i Nevis", "351": "Panama", "352": "Panama", "353": "Panama", "354": "Panama",
       "355": "Panama", "356": "Panama", "357": "Panama", "366": "USA", "367": "USA", "368": "USA", "370": "Panama", "371": "Panama", "372": "Panama", "373": "Panama",
       "375": "Saint Vincent", "376": "Saint Vincent", "377": "Saint Vincent", "412": "Chiny", "413": "Chiny", "414": "Chiny", "422": "Iran", "457": "Mongolia",
       "477": "Hongkong", "511": "Palau", "518": "Wyspy Cooka", "538": "Wyspy Marshalla", "563": "Singapur", "564": "Singapur", "565": "Singapur", "566": "Singapur",
       "572": "Tuvalu", "577": "Vanuatu", "613": "Kamerun", "620": "Komory", "626": "Gabon", "636": "Liberia", "637": "Liberia", "667": "Sierra Leone", "671": "Togo",
       "674": "Tanzania", "677": "Tanzania"}
CONVENIENCE = {"Panama", "Liberia", "Wyspy Marshalla", "Malta", "Belize", "Komory", "Gabon", "Kamerun", "Togo", "Sierra Leone", "Palau", "Tuvalu", "Wyspy Cooka",
               "Saint Kitts i Nevis", "Saint Vincent", "Mongolia", "Tanzania", "Vanuatu", "Antigua i Barbuda", "Madera (Portugalia)", "Cypr", "Barbados"}
SHIP = {3: "holownik/specjalny", 30: "rybacki", 31: "holownik", 32: "holownik", 35: "wojskowy", 36: "żaglowy", 37: "jacht", 40: "szybki", 50: "pilotówka",
        51: "SAR", 52: "holownik", 53: "jednostka portowa", 55: "organy ścigania", 58: "medyczny", 60: "pasażerski", 70: "towarowy", 80: "tankowiec", 90: "inny"}


def _ship_type(t):
    if not isinstance(t, int):
        return ""
    return SHIP.get(t) or SHIP.get(t // 10 * 10, "") or str(t)


def _flag(mmsi) -> str:
    f = MID.get(str(mmsi)[:3], "")
    return f + (" (tania bandera)" if f in CONVENIENCE else "")


def _ws_collect(key: str, box, seconds: int) -> list[dict]:
    """Minimalny klient WebSocket (RFC 6455) dla wss://stream.aisstream.io — tylko biblioteka standardowa."""
    import base64, os as _os, socket, ssl, time
    host = "stream.aisstream.io"
    raw = socket.create_connection((host, 443), timeout=15)
    s = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
    k = base64.b64encode(_os.urandom(16)).decode()
    s.sendall(f"GET /v0/stream HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
    hdr = b""
    while b"\r\n\r\n" not in hdr:
        hdr += s.recv(1024)
    if b" 101 " not in hdr.split(b"\r\n")[0]:
        raise RuntimeError("aisstream: brak zgody na WebSocket: " + hdr.split(b"\r\n")[0].decode())
    buf = hdr.split(b"\r\n\r\n", 1)[1]
    def send(txt: str):
        p = txt.encode(); mask = _os.urandom(4)
        h = bytes([0x81]) + (bytes([0x80 | len(p)]) if len(p) < 126 else bytes([0x80 | 126]) + len(p).to_bytes(2, "big"))
        s.sendall(h + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(p)))
    send(json.dumps({"APIKey": key, "BoundingBoxes": [box], "FilterMessageTypes": ["PositionReport", "ShipStaticData", "StandardClassBPositionReport"]}))
    out, end = [], time.time() + seconds
    s.settimeout(2)
    while time.time() < end:
        try:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
        except (socket.timeout, TimeoutError):
            continue
        while len(buf) >= 2:
            ln = buf[1] & 0x7F; off = 2
            if ln == 126: ln = int.from_bytes(buf[2:4], "big"); off = 4
            elif ln == 127: ln = int.from_bytes(buf[2:10], "big"); off = 10
            if len(buf) < off + ln:
                break
            op, payload, buf = buf[0] & 0x0F, buf[off:off + ln], buf[off + ln:]
            if op in (1, 2):
                try:
                    out.append(json.loads(payload))
                except ValueError:
                    pass
            elif op == 8:
                end = 0
    s.close()
    return out


def ais(wspolrzedne: str, promien_km: str = "30", sekundy: str = "25") -> dict:
    import os
    lat, lon = parse_coords(wspolrzedne)
    r = min(float(promien_km), 300)
    ships: dict[int, dict] = {}
    src = []
    key = os.environ.get("AISSTREAM_KEY")
    if key:
        dlat = r / 111.0; dlon = r / (111.0 * max(math.cos(math.radians(lat)), 0.01))
        msgs = _ws_collect(key, [[lat - dlat, lon - dlon], [lat + dlat, lon + dlon]], min(int(sekundy), 120))
        for m in msgs:
            meta = m.get("MetaData") or {}; mm = meta.get("MMSI")
            if not mm:
                continue
            sh = ships.setdefault(mm, {"mmsi": mm})
            sh.update({"name": (meta.get("ShipName") or "").strip() or sh.get("name", ""), "lat": meta.get("latitude"), "lon": meta.get("longitude"), "time": meta.get("time_utc")})
            body = (m.get("Message") or {})
            pr = body.get("PositionReport") or body.get("StandardClassBPositionReport")
            if pr:
                sh.update({"sog": pr.get("Sog"), "cog": pr.get("Cog"), "nav": pr.get("NavigationalStatus")})
            sd = body.get("ShipStaticData")
            if sd:
                sh.update({"imo": sd.get("ImoNumber"), "callsign": sd.get("CallSign"), "type": sd.get("Type"), "dest": sd.get("Destination")})
        src.append(f"aisstream.io ({len(msgs)} komunikatów w {sekundy} s)")
    else:
        H = {"Digitraffic-User": "AKITA/0.1", "Accept-Encoding": "gzip"}
        d = get_json(f"https://meri.digitraffic.fi/api/ais/v1/locations?latitude={lat}&longitude={lon}&radius={r}", headers=H, timeout=60) or {}
        feats = d.get("features") or []
        for f in feats[:150]:
            p = f["properties"]; c = f["geometry"]["coordinates"]
            ships[f["mmsi"]] = {"mmsi": f["mmsi"], "lat": c[1], "lon": c[0], "sog": p.get("sog"), "cog": p.get("cog"), "nav": p.get("navStat"),
                                "time": datetime.fromtimestamp(p.get("timestampExternal", 0) / 1000, timezone.utc).isoformat()}
        def meta(mm):
            try:
                return mm, get_json(f"https://meri.digitraffic.fi/api/ais/v1/vessels/{mm}", headers=H, timeout=20) or {}
            except Exception:
                return mm, {}
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            for mm, v in ex.map(meta, list(ships)[:60]):
                ships[mm].update({"name": v.get("name", ""), "imo": v.get("imo"), "callsign": v.get("callSign"), "type": v.get("shipType"), "dest": v.get("destination")})
        src.append(f"Digitraffic (Finlandia, bez klucza): {len(feats)} statków" + ("" if feats else " — poza zasięgiem; dla innych akwenów ustaw klucz AISSTREAM_KEY"))
    rows = []
    for sh in ships.values():
        if sh.get("lat") is None:
            continue
        rows.append({"nazwa": sh.get("name") or "", "MMSI": sh["mmsi"], "IMO": sh.get("imo") or "", "bandera": _flag(sh["mmsi"]), "typ": _ship_type(sh.get("type")),
                     "prędkość [kn]": sh.get("sog") if sh.get("sog") is not None else "", "kurs [°]": sh.get("cog") if sh.get("cog") is not None else "",
                     "cel podróży": (sh.get("dest") or "").strip(), "odległość [km]": round(_dist(lat, lon, sh["lat"], sh["lon"]) / 1000, 1),
                     "czas": sh.get("time") or "", "współrzędne": f"{sh['lat']:.5f}, {sh['lon']:.5f}",
                     "link": f"https://www.marinetraffic.com/en/ais/details/ships/mmsi:{sh['mmsi']}"})
    rows.sort(key=lambda x: x["odległość [km]"])
    flags = {}
    for x in rows:
        if x["bandera"]:
            flags[x["bandera"]] = flags.get(x["bandera"], 0) + 1
    return {"środek": f"{lat:.5f}, {lon:.5f}", "promień [km]": r, "źródło": "; ".join(src), "statków": len(rows),
            "tanie bandery": sum(1 for x in rows if "tania" in x["bandera"]),
            "bandery": ", ".join(f"{k}: {v}" for k, v in sorted(flags.items(), key=lambda kv: -kv[1])[:8]), "wyniki": rows}
