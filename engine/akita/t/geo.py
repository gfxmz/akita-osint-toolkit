"""Group "Geolocation and surroundings": GeoConvert, GeoQuery, Gnomon, Eter, Radar, AIS, Spectrum, Guardian, RayLab."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone

from .kit import get_json, q, request

OVERPASS = "https://overpass-api.de/api/interpreter"
BOT_UA = "AKITA/0.1 (OSINT toolkit; +https://github.com/gfxmz)"


# ------------------------------------------------------------------ coordinates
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
        raise ValueError("Coordinates not recognised (DD, DMS, DM or geohash)")
    if len(hemis) >= 2:
        if hemis[0].upper() == "S": lat = -abs(lat)
        if hemis[1].upper() == "W": lon = -abs(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates out of range")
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


def geoconvert(coords: str) -> dict:
    lat, lon = parse_coords(coords)
    rows = [{"format": "DD", "value": f"{lat:.6f}, {lon:.6f}", "coordinates": f"{lat:.6f}, {lon:.6f}"}, {"format": "DMS", "value": f"{dms(lat, 'N', 'S')} {dms(lon, 'E', 'W')}"},
            {"format": "DM", "value": f"{int(abs(lat))}°{(abs(lat) % 1) * 60:.4f}'{'N' if lat >= 0 else 'S'} {int(abs(lon))}°{(abs(lon) % 1) * 60:.4f}'{'E' if lon >= 0 else 'W'}"},
            {"format": "UTM (WGS84)", "value": utm(lat, lon)}, {"format": "geohash", "value": geohash(lat, lon)},
            {"format": "Plus Code (approximate link)", "value": f"https://plus.codes/{lat:.6f},{lon:.6f}"}]
    try:
        d = get_json(f"https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat={lat}&lon={lon}&zoom=18", headers={"Accept-Language": "en", "User-Agent": BOT_UA}, timeout=20)
        if d and d.get("display_name"):
            rows.append({"format": "address (Nominatim)", "value": d["display_name"]})
    except Exception:
        pass
    rows += [{"format": n, "value": u} for n, u in map_links(lat, lon)]
    return {"latitude": round(lat, 6), "longitude": round(lon, 6), "results": rows}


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
        rows.append({"name": t.get("name", ""), "kind": ", ".join(f"{k}={v}" for k, v in t.items() if k in ("amenity", "shop", "tourism", "building", "emergency", "man_made", "office", "leisure", "highway", "railway"))[:120],
                     "distance [m]": round(_dist(lat, lon, la, lo)), "address": " ".join(filter(None, [t.get("addr:street"), t.get("addr:housenumber"), t.get("addr:city")])),
                     "coordinates": f"{la:.6f}, {lo:.6f}", "osm": f"https://www.openstreetmap.org/{e['type']}/{e['id']}"})
    return sorted(rows, key=lambda r: r["distance [m]"])


def geoquery(coords: str, tags: str = "amenity", radius: str = "300") -> dict:
    lat, lon = parse_coords(coords)
    r = min(int(radius), 5000)
    filt = "".join(f'["{k}"="{v}"]' if v else f'["{k}"]' for k, _, v in (t.strip().partition("=") for t in tags.split(";") if t.strip()))
    if not re.fullmatch(r'(\["[\w:]+"(="[^"\]]*")?\])+', filt):
        raise ValueError("Invalid tags (e.g. amenity=cafe;cuisine=pizza)")
    els = _overpass(f"[out:json][timeout:60];nwr{filt}(around:{r},{lat},{lon});out center 300;")
    rows = _elements(els, lat, lon)
    return {"centre": f"{lat:.6f}, {lon:.6f}", "radius [m]": r, "filter": filt, "objects": len(rows), "results": rows}


GUARD = {"police": 'amenity=police', "hospital": 'amenity=hospital', "ambulance station": 'emergency=ambulance_station', "fire station": 'amenity=fire_station',
         "AED (defibrillator)": 'emergency=defibrillator', "shelter": 'amenity=shelter', "pharmacy": 'amenity=pharmacy', "embassy": 'office=diplomatic'}


def guardian(coords: str, radius: str = "2000") -> dict:
    lat, lon = parse_coords(coords)
    r = min(int(radius), 10000)
    parts = "".join(f'nwr["{k}"="{v}"](around:{r},{lat},{lon});' for k, _, v in (x.partition("=") for x in GUARD.values()))
    els = _overpass(f"[out:json][timeout:60];({parts});out center 400;")
    rows = _elements(els, lat, lon)
    for r_ in rows:
        for lab, tag in GUARD.items():
            if tag in r_["kind"]:
                r_["category"] = lab
    counts = {}
    for r_ in rows:
        counts[r_.get("category", "other")] = counts.get(r_.get("category", "other"), 0) + 1
    nearest = {}
    for r_ in rows:
        nearest.setdefault(r_.get("category", "other"), r_)
    summ = {f"nearest: {k}": f"{v['name'] or '(unnamed)'} — {v['distance [m]']} m" for k, v in nearest.items()}
    return {"centre": f"{lat:.6f}, {lon:.6f}", "radius [m]": r, **summ, "results": rows}


# ------------------------------------------------------------------ Gnomon: Sun and Moon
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
    names = ["new moon", "waxing crescent", "first quarter", "waxing gibbous", "full moon", "waning gibbous", "last quarter", "waning crescent"]
    return age, names[int((age / 29.530588853) * 8 + 0.5) % 8], (1 - math.cos(2 * math.pi * age / 29.530588853)) / 2


def gnomon(coords: str, time: str = "", object_height: str = "") -> dict:
    lat, lon = parse_coords(coords)
    dt = datetime.fromisoformat(time.replace("Z", "+00:00")) if time else datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    alt, az = sun_position(lat, lon, dt.astimezone(timezone.utc))
    age, phase, illum = moon_phase(dt.astimezone(timezone.utc))
    summ = {"time (UTC)": dt.astimezone(timezone.utc).isoformat(), "Sun altitude [°]": round(alt, 2), "Sun azimuth [°]": round(az, 2),
            "shadow direction [°]": round((az + 180) % 360, 2), "Moon phase": f"{phase} ({age:.1f} d, illumination {illum * 100:.0f}%)"}
    if alt > 0:
        summ["shadow length / object height"] = round(1 / math.tan(math.radians(alt)), 3)
        if object_height:
            summ["shadow length [m]"] = round(float(object_height) / math.tan(math.radians(alt)), 2)
    rows = []
    day = dt.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    for m in range(0, 24 * 60, 30):
        t = day.timestamp() + m * 60
        a, z = sun_position(lat, lon, datetime.fromtimestamp(t, timezone.utc))
        if a > -6:
            rows.append({"time UTC": datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M"), "altitude [°]": round(a, 1), "azimuth [°]": round(z, 1),
                         "shadow [°]": round((z + 180) % 360, 1), "shadow / height": round(1 / math.tan(math.radians(a)), 2) if a > 1 else ""})
    try:
        d = get_json(f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&date={dt.date()}&formatted=0", timeout=15)
        r = (d or {}).get("results") or {}
        summ.update({"sunrise (UTC)": r.get("sunrise"), "sunset (UTC)": r.get("sunset"), "civil twilight end (UTC)": r.get("civil_twilight_end")})
    except Exception:
        pass
    return {**{k: v for k, v in summ.items() if v is not None}, "results": rows}


# ------------------------------------------------------------------ Eter: Wi‑Fi / GSM
def oui_vendor(mac: str) -> str:
    try:
        st, _, body = request("https://api.macvendors.com/" + q(mac[:8]), timeout=10, limit=4096)
        return body.decode("utf-8", "replace").strip() if st == 200 else "unknown (randomised MAC or not in database)"
    except Exception:
        return "unknown (randomised MAC or not in database)"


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
        raise ValueError("Provide a BSSID (MAC) or cell parameters (mcc, mnc, lac, cid)")
    body["considerIp"] = False
    rows = []
    for name, url in (("BeaconDB", "https://api.beacondb.net/v1/geolocate"),):
        try:
            d = get_json(url, data=body, timeout=30)
            loc = (d or {}).get("location")
            if loc:
                rows.append({"source": name, "result": f"{loc['lat']:.6f}, {loc['lng']:.6f}", "accuracy [m]": d.get("accuracy"),
                             "map": f"https://www.openstreetmap.org/?mlat={loc['lat']}&mlon={loc['lng']}#map=16/{loc['lat']}/{loc['lng']}", "coordinates": f"{loc['lat']:.6f}, {loc['lng']:.6f}"})
            else:
                rows.append({"source": name, "result": "not in database", "accuracy [m]": "", "map": ""})
        except Exception as e:
            rows.append({"source": name, "result": "not in database" if "404" in str(e) else f"error: {str(e)[:150]}", "accuracy [m]": "", "map": ""})
    for n, u in (("WiGLE (account required)", f"https://wigle.net/search?netid={q(bssid)}"), ("BTSearch (PL base stations)", "https://beta.btsearch.pl/"),
                 ("CellMapper", "https://www.cellmapper.net/map"), ("UKE — radio permits", "https://si2pem.gov.pl/")):
        rows.append({"source": n, "result": "link", "accuracy [m]": "", "map": u})
    if bssid:
        for b in body["wifiAccessPoints"]:
            if b["macAddress"] != "00:00:00:00:00:00":
                rows.append({"source": "OUI (vendor)", "result": f"{b['macAddress']}: {oui_vendor(b['macAddress'])}", "accuracy [m]": "", "map": ""})
    return {"results": rows}


# ------------------------------------------------------------------ Radar: aircraft and events
def radar(coords: str, radius_km: str = "50") -> dict:
    lat, lon = parse_coords(coords)
    r = float(radius_km); dlat = r / 111.0; dlon = r / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    rows = []
    try:
        d = get_json(f"https://opensky-network.org/api/states/all?lamin={lat-dlat}&lomin={lon-dlon}&lamax={lat+dlat}&lomax={lon+dlon}", timeout=30)
        for s in (d or {}).get("states") or []:
            if s[6] is None: continue
            rows.append({"type": "aircraft", "identifier": (s[1] or "").strip() or s[0], "details": f"ICAO {s[0]}, country {s[2]}, alt. {s[7] or s[13] or '?'} m, speed {round((s[9] or 0) * 3.6)} km/h, track {s[10]}",
                         "distance [km]": round(_dist(lat, lon, s[6], s[5]) / 1000, 1), "time": datetime.fromtimestamp(s[4] or 0, timezone.utc).isoformat(),
                         "link": f"https://globe.adsbexchange.com/?icao={s[0]}", "coordinates": f"{s[6]:.4f}, {s[5]:.4f}"})
    except Exception as e:
        rows.append({"type": "OpenSky", "identifier": "error", "details": str(e)[:200], "distance [km]": "", "time": "", "link": ""})
    try:
        d = get_json(f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude={lat}&longitude={lon}&maxradiuskm={max(r, 300)}&limit=20&orderby=time", timeout=30)
        for f in (d or {}).get("features") or []:
            p = f["properties"]; c = f["geometry"]["coordinates"]
            rows.append({"type": "earthquake", "identifier": f"M{p.get('mag')}", "details": p.get("place"), "distance [km]": round(_dist(lat, lon, c[1], c[0]) / 1000, 1),
                         "time": datetime.fromtimestamp(p["time"] / 1000, timezone.utc).isoformat(), "link": p.get("url"), "coordinates": f"{c[1]:.4f}, {c[0]:.4f}"})
    except Exception:
        pass
    for n, u in (("ADS-B Exchange", f"https://globe.adsbexchange.com/?lat={lat}&lon={lon}&zoom=9"), ("MarineTraffic", f"https://www.marinetraffic.com/en/ais/home/centerx:{lon}/centery:{lat}/zoom:10"),
                 ("NASA FIRMS (fires)", f"https://firms.modaps.eosdis.nasa.gov/map/#d:24hrs;@{lon},{lat},9z"), ("Liveuamap", "https://liveuamap.com/"),
                 ("Blitzortung (lightning)", f"https://map.blitzortung.org/#8/{lat}/{lon}")):
        rows.append({"type": "link", "identifier": n, "details": "", "distance [km]": "", "time": "", "link": u})
    return {"centre": f"{lat:.6f}, {lon:.6f}", "radius [km]": r, "aircraft count": sum(1 for x in rows if x["type"] == "aircraft"), "results": rows}


# ------------------------------------------------------------------ Spectrum (offline)
BANDS = [(0.1485, 0.2835, "LW — AM long-wave broadcasting (e.g. Polskie Radio 225 kHz)"), (0.5265, 1.6065, "MW — AM medium-wave broadcasting"),
         (1.81, 2.0, "160 m — amateur radio"), (3.5, 3.8, "80 m — amateur radio"), (4.75, 5.06, "60 m — tropical broadcasting / numbers stations"),
         (7.0, 7.2, "40 m — amateur radio"), (8.815, 9.04, "aviation HF (VOLMET, OCEANIC)"), (11.175, 11.175, "HFGCS — US military"),
         (14.0, 14.35, "20 m — amateur radio"), (26.96, 27.41, "CB radio (channels 1–40)"), (50, 52, "6 m — amateur radio"),
         (87.5, 108, "FM broadcasting"), (108, 117.975, "aviation radio navigation (VOR/ILS)"), (118, 137, "aviation — AM voice"),
         (137, 138, "NOAA/Meteor weather satellites (APT/LRPT)"), (144, 146, "2 m — amateur radio"), (146, 174, "professional PMR services, PKP railway 150 MHz"),
         (156, 162.025, "marine VHF (channel 16: 156.8)"), (161.975, 162.025, "AIS — ships"), (174, 230, "DAB+ (digital radio)"),
         (380, 400, "TETRA / public safety"), (406, 406.1, "COSPAS-SARSAT — emergency beacons"), (430, 440, "70 cm — amateur radio"),
         (433.05, 434.79, "ISM 433 MHz — remotes, sensors, LoRa"), (446.0, 446.2, "PMR446 — licence-free walkie-talkies"),
         (470, 694, "DVB-T2 — terrestrial TV"), (703, 788, "LTE/5G band 28 (700 MHz)"), (863, 870, "ISM 868 MHz — LoRaWAN, alarms"),
         (880, 960, "GSM/LTE 900"), (1030, 1030, "secondary radar — interrogation"), (1090, 1090, "ADS-B / Mode S — aircraft"),
         (1164, 1300, "GNSS L5/L2/E5 (GPS, Galileo)"), (1525, 1559, "Inmarsat / satellite communications"), (1559, 1610, "GNSS L1 (GPS, Galileo, GLONASS) — jamming!"),
         (1710, 1880, "GSM/LTE 1800"), (1920, 2170, "UMTS/LTE 2100"), (2400, 2483.5, "Wi‑Fi 2.4 GHz, Bluetooth, drones"),
         (2500, 2690, "LTE 2600"), (3400, 3800, "5G NR (n78)"), (5150, 5875, "Wi‑Fi 5 GHz, drones (5.8 GHz FPV)"), (5925, 7125, "Wi‑Fi 6E")]


def spectrum(frequency: str) -> dict:
    m = re.fullmatch(r"\s*([\d.,]+)\s*(hz|khz|mhz|ghz)?\s*", frequency.lower())
    if not m:
        raise ValueError("Provide a frequency, e.g. 1090 MHz, 433.92, 7.1 MHz")
    v = float(m.group(1).replace(",", ".")); unit = m.group(2) or "mhz"
    mhz = v * {"hz": 1e-6, "khz": 1e-3, "mhz": 1, "ghz": 1e3}[unit]
    rows = [{"band [MHz]": f"{a}–{b}", "allocation": d} for a, b, d in BANDS if a - 0.0005 <= mhz <= b + 0.0005]
    near = sorted(BANDS, key=lambda x: min(abs(mhz - x[0]), abs(mhz - x[1])))[:3]
    rows += [{"band [MHz]": f"{a}–{b}", "allocation": "nearby: " + d} for a, b, d in near if not (a <= mhz <= b)]
    rows += [{"band [MHz]": "link", "allocation": u} for u in ("https://www.uke.gov.pl/akty-prawne/kpuc (Polish National Frequency Allocation Table)",
                                                                     "https://www.sigidwiki.com/ (signal identification)", "http://websdr.org/ (WebSDR receivers)")]
    return {"frequency [MHz]": round(mhz, 6), "wavelength [m]": round(299.792458 / mhz, 4) if mhz else "", "results": rows}


# ------------------------------------------------------------------ RayLab: bearings and triangulation
def _dest(lat, lon, brg, km):
    R = 6371.0; d = km / R; b = math.radians(brg); p = math.radians(lat); l = math.radians(lon)
    p2 = math.asin(math.sin(p) * math.cos(d) + math.cos(p) * math.sin(d) * math.cos(b))
    l2 = l + math.atan2(math.sin(b) * math.sin(d) * math.cos(p), math.cos(d) - math.sin(p) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def _bearing(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c); dl = math.radians(d - b)
    return (math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360


def _intersect(p1, b1, p2, b2):
    """Intersection of two bearings (spherical, after Chris Veness)."""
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


def raylab(points: str) -> dict:
    """Lines: `lat, lon` (point) or `lat, lon @ bearing` (observation with azimuth). Separator: `;` or newline."""
    obs, pts = [], []
    for line in re.split(r"[;\n]+", points):
        if not line.strip(): continue
        c, _, b = line.partition("@")
        p = parse_coords(c)
        (obs.append((p, float(b))) if b.strip() else pts.append(p))
    rows = []
    allp = pts + [o[0] for o in obs]
    for i in range(len(allp) - 1):
        a, b = allp[i], allp[i + 1]
        rows.append({"element": f"segment {i + 1}→{i + 2}", "result": f"{_dist(*a, *b) / 1000:.3f} km, azimuth {_bearing(*a, *b):.1f}°", "map": ""})
    xs = []
    for i in range(len(obs)):
        for j in range(i + 1, len(obs)):
            x = _intersect(obs[i][0], obs[i][1], obs[j][0], obs[j][1])
            if x:
                xs.append(x)
                rows.append({"element": f"bearing intersection {i + 1}×{j + 1}", "result": f"{x[0]:.6f}, {x[1]:.6f}",
                             "map": f"https://www.openstreetmap.org/?mlat={x[0]}&mlon={x[1]}#map=15/{x[0]}/{x[1]}"})
            else:
                rows.append({"element": f"bearing intersection {i + 1}×{j + 1}", "result": "bearings do not intersect", "map": ""})
    for i, (p, b) in enumerate(obs):
        e = _dest(*p, b, 10)
        rows.append({"element": f"bearing {i + 1}: point at 10 km", "result": f"{e[0]:.6f}, {e[1]:.6f}", "map": ""})
    summ = {"points": len(pts), "bearings": len(obs)}
    if xs:
        cl, cn = sum(x[0] for x in xs) / len(xs), sum(x[1] for x in xs) / len(xs)
        summ["estimated position"] = f"{cl:.6f}, {cn:.6f}"
        if len(xs) > 1:
            summ["intersection spread [m]"] = round(max(_dist(cl, cn, *x) for x in xs))
    if not rows:
        raise ValueError("Provide at least two points or two bearings")
    return {**summ, "results": rows}


# ------------------------------------------------------------------ AIS: ships (Digitraffic without a key, aisstream.io with a key)
MID = {"201": "Albania", "205": "Belgium", "209": "Cyprus", "210": "Cyprus", "211": "Germany", "212": "Cyprus", "218": "Germany", "219": "Denmark", "220": "Denmark",
       "224": "Spain", "225": "Spain", "226": "France", "227": "France", "228": "France", "229": "Malta", "230": "Finland", "231": "Faroe Islands",
       "232": "United Kingdom", "233": "United Kingdom", "234": "United Kingdom", "235": "United Kingdom", "236": "Gibraltar", "237": "Greece", "238": "Croatia",
       "239": "Greece", "240": "Greece", "241": "Greece", "244": "Netherlands", "245": "Netherlands", "246": "Netherlands", "247": "Italy", "248": "Malta", "249": "Malta",
       "250": "Ireland", "251": "Iceland", "255": "Madeira (Portugal)", "256": "Malta", "257": "Norway", "258": "Norway", "259": "Norway", "261": "Poland",
       "263": "Portugal", "265": "Sweden", "266": "Sweden", "271": "Turkey", "272": "Ukraine", "273": "Russia", "275": "Latvia", "276": "Estonia", "277": "Lithuania",
       "305": "Antigua and Barbuda", "312": "Belize", "314": "Barbados", "341": "Saint Kitts and Nevis", "351": "Panama", "352": "Panama", "353": "Panama", "354": "Panama",
       "355": "Panama", "356": "Panama", "357": "Panama", "366": "USA", "367": "USA", "368": "USA", "370": "Panama", "371": "Panama", "372": "Panama", "373": "Panama",
       "375": "Saint Vincent", "376": "Saint Vincent", "377": "Saint Vincent", "412": "China", "413": "China", "414": "China", "422": "Iran", "457": "Mongolia",
       "477": "Hong Kong", "511": "Palau", "518": "Cook Islands", "538": "Marshall Islands", "563": "Singapore", "564": "Singapore", "565": "Singapore", "566": "Singapore",
       "572": "Tuvalu", "577": "Vanuatu", "613": "Cameroon", "620": "Comoros", "626": "Gabon", "636": "Liberia", "637": "Liberia", "667": "Sierra Leone", "671": "Togo",
       "674": "Tanzania", "677": "Tanzania"}
CONVENIENCE = {"Panama", "Liberia", "Marshall Islands", "Malta", "Belize", "Comoros", "Gabon", "Cameroon", "Togo", "Sierra Leone", "Palau", "Tuvalu", "Cook Islands",
               "Saint Kitts and Nevis", "Saint Vincent", "Mongolia", "Tanzania", "Vanuatu", "Antigua and Barbuda", "Madeira (Portugal)", "Cyprus", "Barbados"}
SHIP = {3: "tug/special", 30: "fishing", 31: "towing", 32: "towing", 35: "military", 36: "sailing", 37: "pleasure craft", 40: "high-speed craft", 50: "pilot vessel",
        51: "SAR", 52: "tug", 53: "port tender", 55: "law enforcement", 58: "medical", 60: "passenger", 70: "cargo", 80: "tanker", 90: "other"}


def _ship_type(t):
    if not isinstance(t, int):
        return ""
    return SHIP.get(t) or SHIP.get(t // 10 * 10, "") or str(t)


def _flag(mmsi) -> str:
    f = MID.get(str(mmsi)[:3], "")
    return f + (" (flag of convenience)" if f in CONVENIENCE else "")


def _ws_collect(key: str, box, seconds: int) -> list[dict]:
    """Minimal WebSocket client (RFC 6455) for wss://stream.aisstream.io — standard library only."""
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
        raise RuntimeError("aisstream: WebSocket upgrade refused: " + hdr.split(b"\r\n")[0].decode())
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


def ais(coords: str, radius_km: str = "30", seconds: str = "25") -> dict:
    import os
    lat, lon = parse_coords(coords)
    r = min(float(radius_km), 300)
    ships: dict[int, dict] = {}
    src = []
    key = os.environ.get("AISSTREAM_KEY")
    if key:
        dlat = r / 111.0; dlon = r / (111.0 * max(math.cos(math.radians(lat)), 0.01))
        msgs = _ws_collect(key, [[lat - dlat, lon - dlon], [lat + dlat, lon + dlon]], min(int(seconds), 120))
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
        src.append(f"aisstream.io ({len(msgs)} messages in {seconds} s)")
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
        src.append(f"Digitraffic (Finland, no key): {len(feats)} ships" + ("" if feats else " — out of coverage; set AISSTREAM_KEY for other waters"))
    rows = []
    for sh in ships.values():
        if sh.get("lat") is None:
            continue
        rows.append({"name": sh.get("name") or "", "MMSI": sh["mmsi"], "IMO": sh.get("imo") or "", "flag": _flag(sh["mmsi"]), "type": _ship_type(sh.get("type")),
                     "speed [kn]": sh.get("sog") if sh.get("sog") is not None else "", "course [°]": sh.get("cog") if sh.get("cog") is not None else "",
                     "destination": (sh.get("dest") or "").strip(), "distance [km]": round(_dist(lat, lon, sh["lat"], sh["lon"]) / 1000, 1),
                     "time": sh.get("time") or "", "coordinates": f"{sh['lat']:.5f}, {sh['lon']:.5f}",
                     "link": f"https://www.marinetraffic.com/en/ais/details/ships/mmsi:{sh['mmsi']}"})
    rows.sort(key=lambda x: x["distance [km]"])
    flags = {}
    for x in rows:
        if x["flag"]:
            flags[x["flag"]] = flags.get(x["flag"], 0) + 1
    return {"centre": f"{lat:.5f}, {lon:.5f}", "radius [km]": r, "source": "; ".join(src), "ships": len(rows),
            "flags of convenience": sum(1 for x in rows if "convenience" in x["flag"]),
            "flags": ", ".join(f"{k}: {v}" for k, v in sorted(flags.items(), key=lambda kv: -kv[1])[:8]), "results": rows}
