"""Group "Search and people": MultiSearch, PerMutator, Transliterator, PhoneScope, MailScope, Stamp, Bazar."""
from __future__ import annotations

import email
import email.policy
import email.utils
import hashlib
import ipaddress
import re
import unicodedata
from datetime import timezone

from .kit import data, doh, get_json, input_file, q, qp, request


# ================================================================== MultiSearch
def multisearch(query: str, group: str = "", wikipedia: str = "yes") -> dict:
    cat = data("multisearch.json")
    rows = []
    for e in cat["engines"]:
        if group and e["group"] != group:
            continue
        url = e["q"].replace("{q}", q(query))
        if "{b64}" in url:
            import base64
            url = url.replace("{b64}", base64.b64encode(query.encode()).decode())
        note = []
        if e.get("acct"):
            note.append("account required")
        if e.get("paid"):
            note.append("paid")
        if e.get("st") not in ("ok", None):
            note.append({"captcha": "captcha", "login": "login required", "consent": "cookie consent", "limit": "limit",
                         "unc": "unconfirmed", "unt": "untested", "empty": "empty results"}.get(e["st"], e["st"]))
        rows.append({"engine": e["name"], "group": e["group"], "url": url, "notes": ", ".join(note)})
    wiki = []
    if wikipedia in ("yes", "tak", "true", "1"):
        for lang in ("pl", "en"):
            try:
                d = get_json(f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch={q(query)}")
                for r in (d or {}).get("query", {}).get("search", []):
                    wiki.append({"engine": f"Wikipedia ({lang})", "group": "API result",
                                 "url": f"https://{lang}.wikipedia.org/wiki/{qp(r['title'].replace(' ', '_'))}",
                                 "notes": re.sub(r"<[^>]+>", "", r.get("snippet", ""))[:200]})
            except Exception as ex:
                wiki.append({"engine": f"Wikipedia ({lang})", "group": "API result", "url": "", "notes": f"error: {ex}"})
    return {"query": query, "engines": len(rows), "catalogue source": cat["source"], "results": wiki + rows}


# ================================================================== PerMutator
FUNCTIONAL = ["kontakt", "biuro", "info", "office", "admin", "sekretariat", "hr", "rekrutacja", "faktury", "media", "press"]


def _ascii(s: str) -> str:
    s = s.replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def permutator(first_name: str, last_name: str, domains: str = "gmail.com,wp.pl,onet.pl,o2.pl,interia.pl", middle_name: str = "",
               year: str = "") -> dict:
    f, l = _ascii(first_name).lower().strip(), _ascii(last_name).lower().strip()
    if not f or not l:
        raise ValueError("First and last name are required")
    m = _ascii(middle_name).lower().strip()
    fi, li = f[0], l[0]
    base = {f + l, l + f, f"{f}.{l}", f"{l}.{f}", f"{f}_{l}", f"{l}_{f}", f"{f}-{l}", fi + l, f"{fi}.{l}", f + li,
            f"{f}.{li}", l + fi, f"{l}.{fi}", f, l, fi + li, f"{fi}{l}{fi}"}
    if m:
        base |= {f + m[0] + l, f"{f}.{m[0]}.{l}", f"{fi}{m[0]}{l}"}
    if year and re.fullmatch(r"\d{4}", year):
        base |= {f"{f}{l}{year}", f"{f}.{l}{year[2:]}", f"{l}{year[2:]}", f"{f}{year}"}
    logins = sorted(base, key=lambda x: (len(x), x))
    doms = [d.strip().lower() for d in re.split(r"[,\s;]+", domains) if d.strip()]
    rows = [{"login": x, "e-mail": "", "domain": ""} for x in logins]
    rows += [{"login": x, "e-mail": f"{x}@{d}", "domain": d} for d in doms for x in logins]
    rows += [{"login": x, "e-mail": f"{x}@{d}", "domain": d + " (role address)"} for d in doms
             if d not in ("gmail.com", "wp.pl", "onet.pl", "o2.pl", "interia.pl", "outlook.com", "yahoo.com") for x in FUNCTIONAL]
    return {"person": f"{first_name} {last_name}", "logins": len(logins), "addresses": len(rows) - len(logins), "results": rows}


# ================================================================== Transliterator
_SYS = {
    # Cyrillic (Russian / Ukrainian / Belarusian) → Latin systems
    "ISO 9": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                      ["a", "b", "v", "g", "d", "e", "ë", "ž", "z", "i", "j", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                       "u", "f", "h", "c", "č", "š", "ŝ", "ʺ", "y", "ʹ", "è", "û", "â", "ì", "ï", "ê", "g̀", "ŭ"])),
    "BGN/PCGN (English)": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                ["a", "b", "v", "g", "d", "e", "yo", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r",
                                 "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya", "i",
                                 "yi", "ye", "g", "w"])),
    "Polish transcription": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                    ["a", "b", "w", "g", "d", "e", "io", "ż", "z", "i", "j", "k", "ł", "m", "n", "o", "p",
                                     "r", "s", "t", "u", "f", "ch", "c", "cz", "sz", "szcz", "", "y", "", "e", "ju", "ja",
                                     "i", "ji", "je", "g", "ł"])),
    "German (DUDEN)": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                  ["a", "b", "w", "g", "d", "e", "jo", "sch", "s", "i", "i", "k", "l", "m", "n", "o", "p",
                                   "r", "s", "t", "u", "f", "ch", "z", "tsch", "sch", "schtsch", "", "y", "", "e", "ju",
                                   "ja", "i", "ji", "je", "g", "w"])),
    "French": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                          ["a", "b", "v", "g", "d", "e", "io", "j", "z", "i", "ï", "k", "l", "m", "n", "o", "p", "r", "s",
                           "t", "ou", "f", "kh", "ts", "tch", "ch", "chtch", "", "y", "", "e", "iou", "ia", "i", "ï",
                           "ie", "g", "ou"])),
}
_LAT2CYR = [("shch", "щ"), ("szcz", "щ"), ("zh", "ж"), ("kh", "х"), ("ch", "ч"), ("sh", "ш"), ("cz", "ч"), ("sz", "ш"),
            ("ts", "ц"), ("yu", "ю"), ("ju", "ю"), ("ya", "я"), ("ja", "я"), ("yo", "ё"), ("jo", "ё"), ("ye", "е"),
            ("je", "е"), ("ż", "ж"), ("ł", "л"), ("a", "а"), ("b", "б"), ("v", "в"), ("w", "в"), ("g", "г"), ("d", "д"),
            ("e", "е"), ("z", "з"), ("i", "и"), ("y", "ы"), ("j", "й"), ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"),
            ("o", "о"), ("p", "п"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("f", "ф"), ("h", "х"), ("c", "ц")]


def _tr(text: str, table: dict) -> str:
    out = []
    for ch in text:
        lo = ch.lower()
        if lo in table:
            r = table[lo]
            out.append(r.capitalize() if ch != lo and r else r)
        else:
            out.append(ch)
    return "".join(out)


def _to_cyr(text: str) -> str:
    s, out, i = text.lower(), [], 0
    while i < len(s):
        for lat, cyr in _LAT2CYR:
            if s.startswith(lat, i):
                out.append(cyr)
                i += len(lat)
                break
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def translit(text: str) -> dict:
    rows = []
    cyr = bool(re.search(r"[\u0400-\u04FF]", text))
    if cyr:
        for name, table in _SYS.items():
            rows.append({"system": name, "result": _tr(text, table), "notes": ""})
    else:
        c = _to_cyr(text)
        rows.append({"system": "Latin → Cyrillic (approximation for searching)", "result": c, "notes": "check variants е/э, и/ы"})
        for name, table in _SYS.items():
            rows.append({"system": f"{name} (from the Cyrillic above)", "result": _tr(c, table), "notes": "spelling variant"})
    # mojibake repair: UTF-8/CP1251/KOI8-R text decoded with the wrong encoding
    for wrong in ("cp1252", "latin-1", "cp1250"):
        for right in ("utf-8", "cp1251", "koi8-r"):
            try:
                fixed = text.encode(wrong).decode(right)
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            if fixed != text and re.search(r"[\u0400-\u04FFąćęłńóśźż]", fixed):
                rows.append({"system": f"encoding repair: {wrong} → {right}", "result": fixed, "notes": "mojibake"})
    return {"text": text, "script": "Cyrillic" if cyr else "Latin", "results": rows}


# ================================================================== PhoneScope
CC = {"48": "Poland", "380": "Ukraine", "375": "Belarus", "7": "Russia / Kazakhstan", "49": "Germany", "420": "Czechia",
      "421": "Slovakia", "370": "Lithuania", "371": "Latvia", "372": "Estonia", "44": "United Kingdom", "1": "USA / Canada",
      "33": "France", "34": "Spain", "39": "Italy", "31": "Netherlands", "32": "Belgium", "43": "Austria",
      "36": "Hungary", "40": "Romania", "359": "Bulgaria", "373": "Moldova", "995": "Georgia", "374": "Armenia",
      "994": "Azerbaijan", "90": "Turkey", "972": "Israel", "971": "UAE", "86": "China", "91": "India",
      "998": "Uzbekistan", "996": "Kyrgyzstan", "992": "Tajikistan", "993": "Turkmenistan", "46": "Sweden",
      "47": "Norway", "45": "Denmark", "358": "Finland", "353": "Ireland", "41": "Switzerland", "351": "Portugal",
      "30": "Greece", "385": "Croatia", "381": "Serbia", "386": "Slovenia", "387": "Bosnia and Herzegovina",
      "355": "Albania", "389": "North Macedonia", "382": "Montenegro", "61": "Australia", "81": "Japan", "82": "South Korea"}
PL_MOBILE = ("45", "50", "51", "53", "57", "60", "66", "69", "72", "73", "78", "79", "88")


def phonescope(number: str, country_code: str = "48") -> dict:
    digits = re.sub(r"[^\d+]", "", number)
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if not digits.startswith("+"):
        digits = "+" + country_code + digits.lstrip("0") if len(digits.lstrip("0")) <= 10 else "+" + digits
    d = digits[1:]
    cc = next((c for n in (3, 2, 1) if (c := d[:n]) in CC), None)
    if not cc:
        raise ValueError(f"Country code not recognised in {number!r}")
    nsn = d[len(cc):]
    info = {"number": "+" + d, "country": CC[cc], "country code": "+" + cc, "national number": nsn}
    if cc == "48":
        info["valid length"] = "yes" if len(nsn) == 9 else f"NO ({len(nsn)} digits, expected 9)"
        if nsn[:2] in PL_MOBILE:
            info["type"] = "mobile (range originally allocated to mobile operators; the number may have been ported)"
        elif nsn[:2] in ("70",):
            info["type"] = "premium-rate service (700)"
        elif nsn[:3] in ("800", "801", "804"):
            info["type"] = "helpline (800/801)"
        else:
            info["type"] = f"landline or VoIP (area {nsn[:2]})"
    fmt = [("E.164", "+" + d), ("international with 00", "00" + d), ("national", nsn),
           ("with spaces", f"+{cc} " + " ".join(nsn[i:i + 3] for i in range(0, len(nsn), 3))),
           ("with dashes", f"+{cc}-" + "-".join(nsn[i:i + 3] for i in range(0, len(nsn), 3))),
           ("national with spaces", " ".join(nsn[i:i + 3] for i in range(0, len(nsn), 3)))]
    rows = [{"kind": "format", "name": a, "value / link": b} for a, b in fmt]
    links = [("WhatsApp", f"https://wa.me/{d}"), ("Telegram", f"https://t.me/+{d}"),
             ("Viber", f"viber://chat?number=%2B{d}"), ("Signal", f"https://signal.me/#p/+{d}"),
             ("Google (variants)", "https://www.google.com/search?q=" + q(" OR ".join(f'"{v}"' for _, v in fmt[:4]))),
             ("Bing", "https://www.bing.com/search?q=" + q(f'"{nsn}"')),
             ("Yandex", "https://yandex.com/search/?text=" + q(f'"{nsn}"'))]
    if cc == "48":
        links += [("who called: nieznanynumer.pl", f"https://www.nieznanynumer.pl/Numer/{nsn}"),
                  ("who called: ktozadzwonil.pl", f"https://www.ktozadzwonil.pl/numer/{nsn}"),
                  ("tellows PL", f"https://www.tellows.pl/num/{nsn}"),
                  ("UKE: number allocation", "https://numeracja.uke.gov.pl/pl/pstn_numbers"),
                  ("OLX (ads with this number)", "https://www.google.com/search?q=" + q(f'site:olx.pl "{nsn}"'))]
    elif cc in ("7", "380", "375"):
        links += [("GetContact (app)", "https://getcontact.com/"),
                  ("Yandex (Cyrillic)", "https://yandex.ru/search/?text=" + q(f'"{nsn}"'))]
    rows += [{"kind": "link", "name": a, "value / link": b} for a, b in links]
    return {**info, "results": rows}


# ================================================================== MailScope
DISPOSABLE = {"mailinator.com", "10minutemail.com", "guerrillamail.com", "temp-mail.org", "yopmail.com", "trashmail.com",
              "getnada.com", "dispostable.com", "sharklasers.com", "maildrop.cc", "tempmail.dev", "minuteinbox.com",
              "throwawaymail.com", "mohmal.com", "emailondeck.com", "fakeinbox.com", "spamgourmet.com", "mailnesia.com"}


def mailscope(email_: str = "", **kw) -> dict:
    addr = (email_ or kw.get("email", "")).strip().lower()
    m = re.fullmatch(r"([^@\s]+)@([a-z0-9.-]+\.[a-z]{2,})", addr)
    if not m:
        raise ValueError(f"Invalid address: {addr!r}")
    local, dom = m.groups()
    rows = []

    def add(src, field, val):
        if val not in (None, "", []):
            rows.append({"source": src, "field": field, "value": ", ".join(map(str, val)) if isinstance(val, list) else str(val)})

    try:
        mx = doh(dom, "MX")
        add("DNS", "MX", mx or "NONE — the domain does not accept mail")
        txt = doh(dom, "TXT")
        add("DNS", "SPF", [t for t in txt if t.lower().startswith("v=spf1")] or "no SPF")
        dm = [t for t in doh("_dmarc." + dom, "TXT") if t.lower().startswith("v=dmarc1")]
        add("DNS", "DMARC", dm or "no DMARC")
        provider = next((p for k, p in (("google", "Google Workspace / Gmail"), ("outlook", "Microsoft 365"),
                                        ("protection.outlook", "Microsoft 365"), ("wp.pl", "Wirtualna Polska"),
                                        ("onet", "Onet / Ring"), ("interia", "Interia"), ("o2.pl", "o2 / WP"),
                                        ("zoho", "Zoho"), ("protonmail", "Proton"), ("yandex", "Yandex"), ("mail.ru", "Mail.ru"))
                         if any(k in x.lower() for x in mx)), None)
        add("DNS", "mail provider (from MX)", provider or "not recognised / own server")
    except Exception as e:
        add("DNS", "error", str(e))
    add("analysis", "disposable domain", "YES" if dom in DISPOSABLE else "no (built-in list)")
    add("analysis", "role address", "yes" if local.split("+")[0] in FUNCTIONAL else "no")
    if "+" in local:
        add("analysis", "plus alias", f"base address: {local.split('+')[0]}@{dom}")
    if dom in ("gmail.com", "googlemail.com"):
        add("analysis", "Gmail ignores dots", f"canonical address: {local.split('+')[0].replace('.', '')}@gmail.com")
    gh = hashlib.md5(addr.encode()).hexdigest()
    try:
        st, _, _ = request(f"https://www.gravatar.com/avatar/{gh}?d=404", "HEAD", timeout=10)
        add("Gravatar", "avatar", f"YES: https://www.gravatar.com/avatar/{gh}?s=400" if st == 200 else "none")
        if st == 200:
            add("Gravatar", "profile", f"https://gravatar.com/{gh}")
    except Exception as e:
        add("Gravatar", "error", str(e))
    for name, url in (("Google", "https://www.google.com/search?q=" + q(f'"{addr}"')),
                      ("Bing", "https://www.bing.com/search?q=" + q(f'"{addr}"')),
                      ("DuckDuckGo", "https://duckduckgo.com/?q=" + q(f'"{addr}"')),
                      ("Have I Been Pwned (manual)", "https://haveibeenpwned.com/"),
                      ("Epieos (manual)", "https://epieos.com/?q=" + q(addr)),
                      ("Intelligence X", "https://intelx.io/?s=" + q(addr)),
                      ("addresses in the domain (Google)", "https://www.google.com/search?q=" + q(f'"@{dom}"')),
                      ("GitHub (commits)", "https://github.com/search?type=commits&q=" + q(f"author-email:{addr}"))):
        add("link", name, url)
    return {"address": addr, "domain": dom, "results": rows}


# ================================================================== Stamp (e-mail headers)
_IP = re.compile(r"\[?((?:\d{1,3}\.){3}\d{1,3}|[0-9a-fA-F:]{6,}:[0-9a-fA-F]{1,4})\]?")


def stamp(file: str) -> dict:
    raw = input_file(file).read_bytes()
    msg = email.message_from_bytes(raw, policy=email.policy.compat32)
    rows, rel = [], []

    def add(sec, field, val):
        if val not in (None, "", []):
            rows.append({"section": sec, "field": field, "value": str(val)})

    for h in ("From", "Sender", "Reply-To", "Return-Path", "To", "Cc", "Subject", "Date", "Message-ID", "In-Reply-To",
              "References", "X-Mailer", "User-Agent", "X-Originating-IP", "X-Sender-IP", "Thread-Topic", "Thread-Index",
              "X-MS-Exchange-Organization-AuthSource", "X-Google-Smtp-Source"):
        for v in msg.get_all(h) or []:
            add("headers", h, " ".join(str(v).split()))
    frm = email.utils.parseaddr(msg.get("From", ""))[1].lower()
    fdom = frm.split("@")[-1] if "@" in frm else ""
    warn = []
    for h in ("Reply-To", "Return-Path", "Sender"):
        a = email.utils.parseaddr(msg.get(h, ""))[1].lower()
        if a and "@" in a and fdom and a.split("@")[-1] != fdom:
            warn.append(f"{h} in a different domain than From ({a.split('@')[-1]} ≠ {fdom})")
    mid = msg.get("Message-ID", "")
    mdom = mid.strip("<> ").split("@")[-1] if "@" in mid else ""
    if mdom and fdom and not mdom.endswith(fdom) and not fdom.endswith(mdom):
        add("warnings", "Message-ID", f"identifier domain ({mdom}) differs from the sender ({fdom}) — typical for external gateways, check")
    # trasa Received (od najstarszego)
    hops = list(reversed(msg.get_all("Received") or []))
    prev_t = None
    for i, r in enumerate(hops, 1):
        r1 = " ".join(r.split())
        frm_h = re.search(r"from\s+(\S+)(?:\s+\(([^)]*)\))?", r1)
        by_h = re.search(r"by\s+(\S+)", r1)
        ips = [x for x in _IP.findall(frm_h.group(0) if frm_h else "") if _valid_ip(x)]
        t = None
        if ";" in r1:
            try:
                t = email.utils.parsedate_to_datetime(r1.rsplit(";", 1)[1].strip())
            except (TypeError, ValueError):
                t = None
        delay = ""
        if t and prev_t:
            dt = (t - prev_t).total_seconds()
            delay = f" · +{dt:.0f} s" + (" (WARNING: time goes backwards)" if dt < -60 else "")
        prev_t = t or prev_t
        add("route", f"hop {i}", f"{frm_h.group(1) if frm_h else '?'} → {by_h.group(1) if by_h else '?'}"
            f"{' · IP ' + ', '.join(ips) if ips else ''}{' · ' + t.astimezone(timezone.utc).isoformat() if t else ''}{delay}")
        for ip in ips:
            rel.append({"from": frm_h.group(1) if frm_h else "?", "relation": "IP address", "to": ip, "source": "Received"})
    if hops:
        first_ips = [x for x in _IP.findall(" ".join(hops[0].split())) if _valid_ip(x) and not ipaddress.ip_address(x).is_private]
        add("route", "first public address", ", ".join(first_ips) or "none (hidden by the provider)")
    for v in msg.get_all("Authentication-Results") or []:
        v1 = " ".join(v.split())
        for mech in ("spf", "dkim", "dmarc", "arc"):
            mm = re.search(rf"\b{mech}=(\w+)", v1)
            if mm:
                add("authentication", mech.upper(), mm.group(1) + ("" if mm.group(1) == "pass" else "  ← NOT pass"))
    for v in msg.get_all("DKIM-Signature") or []:
        v1 = " ".join(v.split())
        d = re.search(r"\bd=([^;\s]+)", v1)
        s = re.search(r"\bs=([^;\s]+)", v1)
        tt = re.search(r"\bt=(\d+)", v1)
        add("DKIM", "signature", f"domain {d.group(1) if d else '?'}, selector {s.group(1) if s else '?'}"
            + (f", signed at {__import__('datetime').datetime.fromtimestamp(int(tt.group(1)), timezone.utc).isoformat()}" if tt else ""))
        if d and fdom and not fdom.endswith(d.group(1)) and not d.group(1).endswith(fdom):
            warn.append(f"DKIM signed by {d.group(1)}, sender {fdom}")
    for v in msg.get_all("ARC-Seal") or []:
        add("ARC", "seal", " ".join(v.split())[:160])
    date = msg.get("Date")
    if date and prev_t:
        try:
            dd = email.utils.parsedate_to_datetime(date)
            diff = (prev_t - dd).total_seconds()
            add("time", "Date vs last Received", f"{diff:+.0f} s" + ("  ← unusually large difference" if abs(diff) > 3600 else ""))
        except (TypeError, ValueError):
            pass
    for w in warn:
        add("warnings", "inconsistency", w)
    parts = [(p.get_content_type(), p.get_filename()) for p in msg.walk() if not p.is_multipart()]
    for ct, fn in parts:
        add("content", "MIME part", f"{ct}{' · ' + fn if fn else ''}")
    return {"sender": frm, "subject": msg.get("Subject", ""), "hops": len(hops), "warnings": len(warn) +
            sum(1 for r in rows if r["section"] == "warnings"), "results": rows, "relations": rel}


def _valid_ip(x: str) -> bool:
    try:
        ipaddress.ip_address(x)
        return True
    except ValueError:
        return False


# ================================================================== Bazar
BAZAR = [
    ("Poland", "OLX.pl", "https://www.olx.pl/oferty/q-{dash}/?search%5Border%5D=created_at:desc"),
    ("Poland", "Allegro", "https://allegro.pl/listing?string={q}&order=n"),
    ("Poland", "Allegro Lokalnie", "https://allegrolokalnie.pl/oferty/q/{dash}"),
    ("Poland", "Bazoš.pl", "https://www.bazos.pl/search.php?hledat={q}"),
    ("Poland", "Vinted.pl", "https://www.vinted.pl/catalog?search_text={q}&order=newest_first"),
    ("Poland", "Sprzedajemy.pl", "https://sprzedajemy.pl/szukaj?inp_text%5Bv%5D={q}"),
    ("Poland", "Gratka", "https://gratka.pl/szukaj?q={q}"),
    ("Poland", "OTOMOTO", "https://www.otomoto.pl/osobowe/q-{dash}"),
    ("Poland", "Facebook Marketplace", "https://www.facebook.com/marketplace/search/?query={q}"),
    ("East", "OLX.ua", "https://www.olx.ua/uk/list/q-{dash}/"),
    ("East", "OLX.kz", "https://www.olx.kz/list/q-{dash}/"),
    ("East", "OLX.uz", "https://www.olx.uz/list/q-{dash}/"),
    ("East", "Kufar.by", "https://www.kufar.by/l?query={q}"),
    ("East", "Avito", "https://www.avito.ru/rossiya?q={q}"),
    ("World", "Marktplaats.nl", "https://www.marktplaats.nl/q/{dash}/"),
    ("World", "2dehands.be", "https://www.2dehands.be/q/{dash}/"),
    ("World", "Bazoš.cz", "https://www.bazos.cz/search.php?hledat={q}"),
    ("World", "Bazoš.sk", "https://www.bazos.sk/search.php?hledat={q}"),
    ("World", "Kleinanzeigen.de", "https://www.kleinanzeigen.de/s-{dash}/k0"),
    ("World", "eBay (newest first)", "https://www.ebay.com/sch/i.html?_sop=10&_nkw={q}"),
    ("World", "Google: classifieds", "https://www.google.com/search?q={q}+classified+OR+for+sale&tbs=qdr:m"),
]


def bazar(query: str) -> dict:
    dash = re.sub(r"\s+", "-", query.strip().lower())
    rows = [{"region": r, "service": n, "url": u.replace("{q}", q(query)).replace("{dash}", qp(dash))} for r, n, u in BAZAR]
    return {"query": query, "services": len(rows), "note": "use Watches to monitor new listings",
            "results": rows}
