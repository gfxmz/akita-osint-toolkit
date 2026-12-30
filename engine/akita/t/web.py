"""Grupa „Strony, domeny i infrastruktura”: LinkScope, TimeLab, SafeCheck, PatternLab, MyIP."""
from __future__ import annotations

import concurrent.futures as cf
import re
import urllib.parse
from datetime import datetime, timezone

from .kit import doh, get_json, input_file, q, request


# ================================================================== LinkScope
def _ts(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def id_times(url: str) -> list[dict]:
    """Czas zapisany w identyfikatorach i adresach."""
    out = []
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    path = u.path
    def add(kind, val, t):
        out.append({"rodzaj": "czas z identyfikatora", "nazwa": kind, "wartość": f"{val} → {t}"})
    m = re.search(r"/status(?:es)?/(\d{15,20})", path)
    if m and any(h in host for h in ("twitter.com", "x.com", "nitter")):
        add("X/Twitter (snowflake)", m.group(1), _ts((int(m.group(1)) >> 22) + 1288834974657))
    for m in re.finditer(r"(?<!\d)(\d{17,20})(?!\d)", path):
        if "discord" in host:
            add("Discord (snowflake)", m.group(1), _ts((int(m.group(1)) >> 22) + 1420070400000))
    m = re.search(r"/video/(\d{18,20})", path)
    if m and "tiktok" in host:
        add("TikTok (id >> 32)", m.group(1), _ts((int(m.group(1)) >> 32) * 1000))
    m = re.search(r"/(?:p|reel|tv)/([A-Za-z0-9_-]{8,14})", path)
    if m and "instagram" in host:
        alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        mid = 0
        for ch in m.group(1)[:11]:
            mid = mid * 64 + alpha.index(ch)
        add("Instagram (shortcode → id)", m.group(1), _ts((mid >> 23) + 1314220021721))
    for m in re.finditer(r"(?<!\d)(1[0-9]{9})(?:(\d{3}))?(?!\d)", url):
        sec = int(m.group(1))
        if 946684800 <= sec <= 2524608000:
            add("znacznik Unix" + (" (ms)" if m.group(2) else ""), m.group(0), _ts(sec * 1000 + int(m.group(2) or 0)))
    m = re.search(r"/((?:19|20)\d{2})[/-](0[1-9]|1[0-2])(?:[/-](0[1-9]|[12]\d|3[01]))?/", path)
    if m:
        out.append({"rodzaj": "czas z identyfikatora", "nazwa": "data w ścieżce", "wartość": "-".join(x for x in m.groups() if x)})
    return out


def linkscope(url: str, max_skokow: str = "15") -> dict:
    if not re.match(r"(?i)^https?://", url):
        url = "https://" + url
    rows, rel, cur = [], [], url
    for i in range(int(max_skokow)):
        st, h, _ = request(cur, "GET", redirects=False, timeout=15, limit=65536)
        loc = h.get("Location") or h.get("location")
        refresh = None
        rows.append({"rodzaj": "przekierowanie", "nazwa": f"krok {i + 1}: HTTP {st}", "wartość": cur})
        if not loc and st == 200:
            st2, _, body = request(cur, "GET", timeout=15, limit=200_000)
            m = re.search(rb'http-equiv=["\']?refresh["\']?[^>]*content=["\'][^"\']*url=([^"\'>]+)', body, re.I)
            if m:
                refresh = m.group(1).decode("utf-8", "replace").strip()
        nxt = loc or refresh
        if not nxt:
            break
        nxt = urllib.parse.urljoin(cur, nxt)
        if urllib.parse.urlsplit(cur).netloc != urllib.parse.urlsplit(nxt).netloc:
            rel.append({"od": urllib.parse.urlsplit(cur).netloc, "relacja": "przekierowuje do",
                        "do": urllib.parse.urlsplit(nxt).netloc, "źródło": "LinkScope"})
        if refresh:
            rows.append({"rodzaj": "przekierowanie", "nazwa": "meta refresh", "wartość": nxt})
        cur = nxt
    final = urllib.parse.urlsplit(cur)
    track = [k for k, _ in urllib.parse.parse_qsl(final.query) if re.match(r"(utm_|fbclid|gclid|mc_|yclid|igshid|si$|ref)", k)]
    if track:
        rows.append({"rodzaj": "analiza", "nazwa": "parametry śledzące", "wartość": ", ".join(track)})
    rows += id_times(url) + (id_times(cur) if cur != url else [])
    return {"adres": url, "adres końcowy": cur, "przekierowań": len(rel), "wyniki": rows, "relations": rel}


# ================================================================== TimeLab
def timelab(url: str) -> dict:
    target = re.sub(r"(?i)^https?://", "", url).rstrip("/")
    rows = []
    try:
        d = get_json(f"https://web.archive.org/cdx/search/cdx?url={q(target)}&output=json&fl=timestamp,original,statuscode,digest&collapse=digest&limit=-2000", timeout=60)
        caps = (d or [])[1:]
        if caps:
            rows.append({"źródło": "Wayback Machine", "data": _wb(caps[0][0]), "status": caps[0][2], "url": f"https://web.archive.org/web/{caps[0][0]}/{caps[0][1]}", "uwagi": "najstarsza unikalna wersja (z ostatnich 2000)"})
            years = {}
            for c in caps:
                years[c[0][:4]] = years.get(c[0][:4], 0) + 1
            for c in caps[-25:]:
                rows.append({"źródło": "Wayback Machine", "data": _wb(c[0]), "status": c[2], "url": f"https://web.archive.org/web/{c[0]}/{c[1]}", "uwagi": f"skrót treści {c[3][:10]}"})
            rows.append({"źródło": "Wayback Machine", "data": "", "status": "", "url": f"https://web.archive.org/web/*/{target}*",
                         "uwagi": "zmiany treści wg lat: " + ", ".join(f"{y}: {n}" for y, n in sorted(years.items()))})
        else:
            rows.append({"źródło": "Wayback Machine", "data": "", "status": "", "url": f"https://web.archive.org/web/*/{target}", "uwagi": "brak kopii"})
    except Exception as e:
        rows.append({"źródło": "Wayback Machine", "data": "", "status": "błąd", "url": "", "uwagi": str(e)})
    try:
        d = get_json(f"https://arquivo.pt/wayback/cdx?url={q(target)}&output=json&limit=5", timeout=30)
        items = d if isinstance(d, list) else []
        rows.append({"źródło": "Arquivo.pt", "data": _wb(items[0]["timestamp"]) if items else "", "status": "",
                     "url": f"https://arquivo.pt/wayback/{items[0]['timestamp']}/{target}" if items else "",
                     "uwagi": f"{len(items)} kopii (pierwsze 5)" if items else "brak kopii"})
    except Exception as e:
        rows.append({"źródło": "Arquivo.pt", "data": "", "status": "błąd", "url": "", "uwagi": str(e)[:200]})
    for name, u in (("archive.today", f"https://archive.ph/{target}"), ("Google cache / wyszukiwanie", "https://www.google.com/search?q=" + q(f"site:{target}")),
                    ("Common Crawl index", "https://index.commoncrawl.org/"), ("Zapisz teraz w Wayback", f"https://web.archive.org/save/{url}")):
        rows.append({"źródło": name, "data": "", "status": "", "url": u, "uwagi": "odnośnik"})
    return {"adres": target, "kopii Wayback (unikalne treści)": sum(1 for r in rows if r["źródło"] == "Wayback Machine" and r["status"] not in ("", "błąd")),
            "wyniki": rows}


def _wb(ts: str) -> str:
    return f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]} {ts[8:10]}:{ts[10:12]}" if len(ts) >= 12 else ts


# ================================================================== SafeCheck: podróbki domeny
KEYB = {"q": "wa", "w": "qes", "e": "wrd", "r": "etf", "t": "ryg", "y": "tuh", "u": "yij", "i": "uok", "o": "ipl", "p": "o",
        "a": "qsz", "s": "awdz", "d": "sefx", "f": "drgc", "g": "fthv", "h": "gyjb", "j": "hukn", "k": "jilm", "l": "kop",
        "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb", "b": "vghn", "n": "bhjm", "m": "njk"}
HOMO = {"o": ["0", "о"], "a": ["а", "4"], "e": ["е", "3"], "i": ["1", "l", "і"], "l": ["1", "i"], "c": ["с"], "p": ["р"],
        "x": ["х"], "y": ["у"], "s": ["5", "ѕ"], "m": ["rn"], "w": ["vv"], "d": ["cl"], "g": ["q"]}
TLDS = ["com", "pl", "net", "org", "eu", "info", "biz", "co", "io", "com.pl", "online", "site", "shop", "xyz", "top"]


def variants(domain: str) -> dict[str, str]:
    name, _, tld = domain.partition(".")
    out: dict[str, str] = {}
    def add(n, kind, t=tld):
        if n and n != name and re.fullmatch(r"[a-z0-9\-\u0400-\u04ff]+", n):
            out.setdefault(f"{n}.{t}", kind)
    for i in range(len(name)):
        add(name[:i] + name[i + 1:], "pominięcie znaku")
        add(name[:i] + name[i] + name[i:], "podwojenie znaku")
        if i < len(name) - 1:
            add(name[:i] + name[i + 1] + name[i] + name[i + 2:], "zamiana sąsiednich")
        for k in KEYB.get(name[i], ""):
            add(name[:i] + k + name[i + 1:], "sąsiedni klawisz")
        for h in HOMO.get(name[i], []):
            add(name[:i] + h + name[i + 1:], "podobny znak" + (" (cyrylica)" if re.search(r"[\u0400-\u04ff]", h) else ""))
        if 0 < i < len(name):
            add(name[:i] + "-" + name[i:], "dodany myślnik")
    for t in TLDS:
        if t != tld:
            add(name, "inna końcówka", t) if False else out.setdefault(f"{name}.{t}", "inna końcówka")
    for pre in ("www", "secure", "login", "konto", "my"):
        out.setdefault(f"{pre}{name}.{tld}", "dodany przedrostek")
        out.setdefault(f"{pre}-{name}.{tld}", "dodany przedrostek")
    for suf in ("-pl", "-login", "-online", "-secure", "-support", "24"):
        out.setdefault(f"{name}{suf}.{tld}", "dodany przyrostek")
    return out


def safecheck(domena: str, limit: str = "400") -> dict:
    domena = re.sub(r"(?i)^https?://", "", domena).split("/")[0].lower().removeprefix("www.")
    vs = list(variants(domena).items())[: int(limit)]
    def check(item):
        d, kind = item
        try:
            puny = d.encode("idna").decode()
        except UnicodeError:
            return None
        try:
            a = doh(puny, "A")
            mx = doh(puny, "MX") if a else []
        except Exception:
            return None
        if a or mx:
            return {"domena": d, "punycode": puny if puny != d else "", "rodzaj": kind, "A": ", ".join(a[:3]), "MX": ", ".join(mx[:2])}
        return None
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        found = [r for r in ex.map(check, vs) if r]
    rel = [{"od": domena, "relacja": "podobna domena", "do": r["domena"], "źródło": "SafeCheck"} for r in found]
    links = [{"domena": "", "punycode": "", "rodzaj": "odnośnik", "A": n, "MX": u} for n, u in (
        ("Google Safe Browsing", f"https://transparencyreport.google.com/safe-browsing/search?url={domena}"),
        ("VirusTotal", f"https://www.virustotal.com/gui/domain/{domena}"), ("urlscan.io", f"https://urlscan.io/search/#{domena}"),
        ("CERT Polska — lista ostrzeżeń", "https://hole.cert.pl/domains/v2/domains.txt"))]
    try:
        st, _, body = request("https://hole.cert.pl/domains/v2/domains.txt", timeout=30, limit=50_000_000)
        cert = set(body.decode("utf-8", "replace").split()) if st == 200 else set()
        hits = [r for r in found if r["domena"] in cert] + ([{"domena": domena}] if domena in cert else [])
        for r in hits:
            r["rodzaj"] = (r.get("rodzaj", "") + " · NA LIŚCIE OSTRZEŻEŃ CERT POLSKA").strip(" ·")
        cert_info = f"{len(hits)} trafień na liście CERT Polska ({len(cert)} domen)"
    except Exception as e:
        cert_info = f"lista CERT Polska niedostępna: {e}"
    return {"domena": domena, "sprawdzonych wariantów": len(vs), "zarejestrowanych / aktywnych": len(found),
            "CERT Polska": cert_info, "wyniki": found + links, "relations": rel}


# ================================================================== PatternLab
def _pesel(s):
    w = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3]
    return (10 - sum(int(a) * b for a, b in zip(s[:10], w)) % 10) % 10 == int(s[10])


def _nip(s):
    w = [6, 5, 7, 2, 3, 4, 5, 6, 7]
    c = sum(int(a) * b for a, b in zip(s[:9], w)) % 11
    return c != 10 and c == int(s[9])


def _regon9(s):
    w = [8, 9, 2, 3, 4, 5, 6, 7]
    return sum(int(a) * b for a, b in zip(s[:8], w)) % 11 % 10 == int(s[8])


def _luhn(s):
    d = [int(x) for x in s][::-1]
    return sum(d[0::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2]) and (sum(d[0::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])) % 10 == 0


def _iban(s):
    s = s.replace(" ", "").upper()
    r = s[4:] + s[:4]
    return len(s) >= 15 and int("".join(str(int(c, 36)) for c in r)) % 97 == 1


def _dowod(s):
    v = {c: i for i, c in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
    w = [7, 3, 1, 0, 7, 3, 1, 7, 3]
    s = s.upper()
    return sum(v[c] * x for c, x in zip(s, w) if x) % 10 == int(s[3])


PATTERNS = [
    ("e-mail", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", None),
    ("telefon PL", r"(?<![\d+])(?:\+48[\s-]?)?(?:\d{3}[\s-]?\d{3}[\s-]?\d{3})(?!\d)", None),
    ("PESEL", r"(?<!\d)\d{11}(?!\d)", _pesel),
    ("NIP", r"(?<!\d)\d{3}-?\d{3}-?\d{2}-?\d{2}(?!\d)", lambda s: _nip(re.sub(r"\D", "", s))),
    ("REGON", r"(?<!\d)\d{9}(?!\d)", _regon9),
    ("KRS", r"(?i)KRS[:\s]*(\d{10})", None),
    ("dowód osobisty", r"(?<![A-Z])[A-Z]{3}\d{6}(?!\d)", _dowod),
    ("IBAN", r"(?<![A-Z])[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,4})?", _iban),
    ("karta płatnicza", r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", lambda s: _luhn(re.sub(r"\D", "", s)) and 13 <= len(re.sub(r"\D", "", s)) <= 19),
    ("IMEI", r"(?<!\d)\d{15}(?!\d)", _luhn),
    ("VIN", r"(?<![A-Z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])", lambda s: bool(re.search(r"\d", s)) and bool(re.search(r"[A-Z]", s))),
    ("współrzędne GPS", r"-?\d{1,2}\.\d{4,},\s*-?\d{1,3}\.\d{4,}", None),
    ("IPv4", r"(?<!\d)(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?!\d)", None),
    ("URL", r"https?://[^\s\"'<>]+", None),
    ("Bitcoin", r"\b(?:bc1[a-z0-9]{25,59}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})\b", None),
    ("Ethereum", r"\b0x[a-fA-F0-9]{40}\b", None),
    ("MRZ (dokument)", r"[A-Z0-9<]{30,44}", lambda s: s.count("<") >= 3),
    ("nick / wzmianka", r"(?<![\w@])@[A-Za-z0-9_]{3,30}\b", None),
]


def patternlab(plik: str = "", tekst: str = "") -> dict:
    if plik:
        p = input_file(plik)
        raw = p.read_bytes()
        if p.suffix.lower() == ".docx":
            import zipfile
            with zipfile.ZipFile(p) as z:
                raw = re.sub(rb"<[^>]+>", b" ", z.read("word/document.xml"))
        text = raw.decode("utf-8", "replace")
        if text.count("\ufffd") > len(text) / 20:
            text = raw.decode("cp1250", "replace")
        if p.suffix.lower() in (".html", ".htm"):
            text = re.sub(r"<[^>]+>", " ", text)
    else:
        text = tekst
    if not text.strip():
        raise ValueError("Podaj plik albo tekst")
    rows, seen = [], set()
    for cat, rx, check in PATTERNS:
        for m in re.finditer(rx, text):
            val = m.group(1) if m.groups() else m.group(0)
            key = (cat, val)
            if key in seen:
                continue
            ok = check(re.sub(r"\s", "", val) if cat not in ("NIP", "karta płatnicza") else val) if check else None
            if check and not ok:
                continue
            seen.add(key)
            ctx = text[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")
            rows.append({"kategoria": cat, "wartość": val, "suma kontrolna": "poprawna" if check else "", "kontekst": ctx})
    counts = {}
    for r in rows:
        counts[r["kategoria"]] = counts.get(r["kategoria"], 0) + 1
    return {"znaków": len(text), "trafień": len(rows), "kategorie": ", ".join(f"{k}: {v}" for k, v in counts.items()), "wyniki": rows}


# ================================================================== MyIP (adres widziany przez Internet na danej trasie)
def myip() -> dict:
    rows = []
    for name, url in (("ipify", "https://api.ipify.org?format=json"), ("ipwho.is", "https://ipwho.is/"),
                      ("Tor check", "https://check.torproject.org/api/ip")):
        try:
            d = get_json(url, timeout=15)
            rows.append({"źródło": name, "wynik": ", ".join(f"{k}={v}" for k, v in (d or {}).items()
                                                            if k in ("ip", "IP", "IsTor", "country", "city", "connection"))[:300]})
        except Exception as e:
            rows.append({"źródło": name, "wynik": f"błąd: {e}"})
    return {"wyniki": rows}


# ================================================================== Traceroute z geolokalizacją skoków
def _private(ip: str) -> bool:
    import ipaddress
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or ip.startswith("100.64.")
    except ValueError:
        return True


def traceroute(host: str, max_skokow: str = "30") -> dict:
    import subprocess
    import sys
    if not re.fullmatch(r"[A-Za-z0-9.:-]{1,253}", host):
        raise ValueError("Niepoprawna domena lub IP")
    if sys.platform == "win32":
        cmd = ["tracert", "-d", "-w", "1000", "-h", str(int(max_skokow)), host]
    else:
        cmd = ["traceroute", "-n", "-w", "1", "-m", str(int(max_skokow)), host]
    p = subprocess.run(cmd, capture_output=True, timeout=240)
    out = p.stdout.decode("cp852" if sys.platform == "win32" else "utf-8", "replace")
    hops = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(.*)$", line)
        if not m:
            continue
        rest = m.group(2)
        ip = re.findall(r"(\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]{6,}:[0-9a-fA-F]+)\s*$", rest.strip())
        times = [int(x) for x in re.findall(r"<?(\d+)\s*ms", rest)]
        hops.append({"skok": int(m.group(1)), "IP": ip[0] if ip else "*",
                     "czas [ms]": round(sum(times) / len(times)) if times else ""})
    geo: dict[str, dict] = {}
    def look(ip):
        try:
            return ip, get_json(f"https://ipwho.is/{ip}", timeout=15) or {}
        except Exception:
            return ip, {}
    pub = sorted({h["IP"] for h in hops if h["IP"] != "*" and not _private(h["IP"])})
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        geo = dict(ex.map(look, pub))
    rows, rel, prev = [], [], None
    for h in hops:
        g = geo.get(h["IP"], {})
        conn = g.get("connection") or {}
        lat, lon = g.get("latitude"), g.get("longitude")
        rows.append({**h, "AS": f"AS{conn['asn']}" if conn.get("asn") else "", "operator": conn.get("org") or conn.get("isp") or ("sieć prywatna" if h["IP"] != "*" and _private(h["IP"]) else ""),
                     "kraj": g.get("country_code") or "", "miasto": g.get("city") or "",
                     "współrzędne": f"{lat:.4f}, {lon:.4f}" if isinstance(lat, (int, float)) and (lat or lon) else ""})
        if h["IP"] != "*":
            if prev:
                rel.append({"od": prev, "relacja": "następny skok", "do": h["IP"], "źródło": "Traceroute"})
            prev = h["IP"]
    # kontrola fizyczna: sygnał w światłowodzie pokonuje ok. 100 km na 1 ms RTT (200 000 km/s, tam i z powrotem)
    from .geo import _dist
    ref = None
    for r in rows:
        r["uwagi"] = ""
        if not r["współrzędne"]:
            continue
        la, lo = (float(x) for x in r["współrzędne"].split(","))
        if ref is None:
            ref = (la, lo, r["czas [ms]"] or 0)
            continue
        rtt = r["czas [ms]"] if isinstance(r["czas [ms]"], int) else None
        km = _dist(ref[0], ref[1], la, lo) / 1000
        if rtt is not None and km > (rtt + 5) * 100:
            r["uwagi"] = f"niemożliwe przy RTT {rtt} ms ({km:.0f} km): anycast/CDN, baza podaje miejsce rejestracji sieci"
            r["kraj"] = f"{r['kraj']}?"
            r["współrzędne"] = ""
    countries = []
    for r in rows:
        if r["kraj"] and not r["kraj"].endswith("?") and (not countries or countries[-1] != r["kraj"]):
            countries.append(r["kraj"])
    return {"cel": host, "skoków": len(hops), "osiągnięty": "tak" if hops and hops[-1]["IP"] != "*" else "nie / filtrowany",
            "kraje na trasie": " → ".join(countries), "uwaga": "położenie skoków z bazy ipwho.is jest przybliżone; skoki sprzeczne z opóźnieniem (anycast/CDN) są oznaczone i pominięte na mapie",
            "skoki anycast/CDN": sum(1 for r in rows if r.get("uwagi")),
            "wyniki": rows, "relations": rel}
