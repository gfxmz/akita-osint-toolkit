"""Grupa „Wyszukiwanie i osoby”: MultiSearch, PerMutator, Transliterator, PhoneScope, MailScope, Stamp, Bazar."""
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
def multisearch(fraza: str, grupa: str = "", wikipedia: str = "tak") -> dict:
    cat = data("multisearch.json")
    rows = []
    for e in cat["engines"]:
        if grupa and e["group"] != grupa:
            continue
        url = e["q"].replace("{q}", q(fraza))
        if "{b64}" in url:
            import base64
            url = url.replace("{b64}", base64.b64encode(fraza.encode()).decode())
        note = []
        if e.get("acct"):
            note.append("wymaga konta")
        if e.get("paid"):
            note.append("płatne")
        if e.get("st") not in ("ok", None):
            note.append({"captcha": "captcha", "login": "logowanie", "consent": "zgoda cookies", "limit": "limit",
                         "unc": "niepotwierdzone", "unt": "nie sprawdzono", "empty": "puste wyniki"}.get(e["st"], e["st"]))
        rows.append({"wyszukiwarka": e["name"], "grupa": e["group"], "url": url, "uwagi": ", ".join(note)})
    wiki = []
    if wikipedia in ("tak", "true", "1"):
        for lang in ("pl", "en"):
            try:
                d = get_json(f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=5&srsearch={q(fraza)}")
                for r in (d or {}).get("query", {}).get("search", []):
                    wiki.append({"wyszukiwarka": f"Wikipedia ({lang})", "grupa": "wynik API",
                                 "url": f"https://{lang}.wikipedia.org/wiki/{qp(r['title'].replace(' ', '_'))}",
                                 "uwagi": re.sub(r"<[^>]+>", "", r.get("snippet", ""))[:200]})
            except Exception as ex:
                wiki.append({"wyszukiwarka": f"Wikipedia ({lang})", "grupa": "wynik API", "url": "", "uwagi": f"błąd: {ex}"})
    return {"fraza": fraza, "wyszukiwarek": len(rows), "źródło katalogu": cat["source"], "wyniki": wiki + rows}


# ================================================================== PerMutator
FUNCTIONAL = ["kontakt", "biuro", "info", "office", "admin", "sekretariat", "hr", "rekrutacja", "faktury", "media", "press"]


def _ascii(s: str) -> str:
    s = s.replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def permutator(imie: str, nazwisko: str, domeny: str = "gmail.com,wp.pl,onet.pl,o2.pl,interia.pl", drugie: str = "",
               rok: str = "") -> dict:
    f, l = _ascii(imie).lower().strip(), _ascii(nazwisko).lower().strip()
    if not f or not l:
        raise ValueError("Podaj imię i nazwisko")
    m = _ascii(drugie).lower().strip()
    fi, li = f[0], l[0]
    base = {f + l, l + f, f"{f}.{l}", f"{l}.{f}", f"{f}_{l}", f"{l}_{f}", f"{f}-{l}", fi + l, f"{fi}.{l}", f + li,
            f"{f}.{li}", l + fi, f"{l}.{fi}", f, l, fi + li, f"{fi}{l}{fi}"}
    if m:
        base |= {f + m[0] + l, f"{f}.{m[0]}.{l}", f"{fi}{m[0]}{l}"}
    if rok and re.fullmatch(r"\d{4}", rok):
        base |= {f"{f}{l}{rok}", f"{f}.{l}{rok[2:]}", f"{l}{rok[2:]}", f"{f}{rok}"}
    logins = sorted(base, key=lambda x: (len(x), x))
    doms = [d.strip().lower() for d in re.split(r"[,\s;]+", domeny) if d.strip()]
    rows = [{"login": x, "e-mail": "", "domena": ""} for x in logins]
    rows += [{"login": x, "e-mail": f"{x}@{d}", "domena": d} for d in doms for x in logins]
    rows += [{"login": x, "e-mail": f"{x}@{d}", "domena": d + " (adres funkcyjny)"} for d in doms
             if d not in ("gmail.com", "wp.pl", "onet.pl", "o2.pl", "interia.pl", "outlook.com", "yahoo.com") for x in FUNCTIONAL]
    return {"osoba": f"{imie} {nazwisko}", "loginów": len(logins), "adresów": len(rows) - len(logins), "wyniki": rows}


# ================================================================== Transliterator
_SYS = {
    # cyrylica (rosyjska / ukraińska / białoruska) → systemy łacińskie
    "ISO 9": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                      ["a", "b", "v", "g", "d", "e", "ë", "ž", "z", "i", "j", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                       "u", "f", "h", "c", "č", "š", "ŝ", "ʺ", "y", "ʹ", "è", "û", "â", "ì", "ï", "ê", "g̀", "ŭ"])),
    "BGN/PCGN (ang.)": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                ["a", "b", "v", "g", "d", "e", "yo", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r",
                                 "s", "t", "u", "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya", "i",
                                 "yi", "ye", "g", "w"])),
    "polska transkrypcja": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                    ["a", "b", "w", "g", "d", "e", "io", "ż", "z", "i", "j", "k", "ł", "m", "n", "o", "p",
                                     "r", "s", "t", "u", "f", "ch", "c", "cz", "sz", "szcz", "", "y", "", "e", "ju", "ja",
                                     "i", "ji", "je", "g", "ł"])),
    "niemiecka (DUDEN)": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
                                  ["a", "b", "w", "g", "d", "e", "jo", "sch", "s", "i", "i", "k", "l", "m", "n", "o", "p",
                                   "r", "s", "t", "u", "f", "ch", "z", "tsch", "sch", "schtsch", "", "y", "", "e", "ju",
                                   "ja", "i", "ji", "je", "g", "w"])),
    "francuska": dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґў",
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


def translit(tekst: str) -> dict:
    rows = []
    cyr = bool(re.search(r"[\u0400-\u04FF]", tekst))
    if cyr:
        for name, table in _SYS.items():
            rows.append({"system": name, "wynik": _tr(tekst, table), "uwagi": ""})
    else:
        c = _to_cyr(tekst)
        rows.append({"system": "łacinka → cyrylica (przybliżenie do wyszukiwania)", "wynik": c, "uwagi": "sprawdź warianty е/э, и/ы"})
        for name, table in _SYS.items():
            rows.append({"system": f"{name} (z cyrylicy wyżej)", "wynik": _tr(c, table), "uwagi": "wariant zapisu"})
    # naprawa krzaczków: tekst UTF-8/CP1251/KOI8-R odczytany w złym kodowaniu
    for wrong in ("cp1252", "latin-1", "cp1250"):
        for right in ("utf-8", "cp1251", "koi8-r"):
            try:
                fixed = tekst.encode(wrong).decode(right)
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
            if fixed != tekst and re.search(r"[\u0400-\u04FFąćęłńóśźż]", fixed):
                rows.append({"system": f"naprawa kodowania: {wrong} → {right}", "wynik": fixed, "uwagi": "krzaczki"})
    return {"tekst": tekst, "pismo": "cyrylica" if cyr else "łacinka", "wyniki": rows}


# ================================================================== PhoneScope
CC = {"48": "Polska", "380": "Ukraina", "375": "Białoruś", "7": "Rosja / Kazachstan", "49": "Niemcy", "420": "Czechy",
      "421": "Słowacja", "370": "Litwa", "371": "Łotwa", "372": "Estonia", "44": "Wielka Brytania", "1": "USA / Kanada",
      "33": "Francja", "34": "Hiszpania", "39": "Włochy", "31": "Holandia", "32": "Belgia", "43": "Austria",
      "36": "Węgry", "40": "Rumunia", "359": "Bułgaria", "373": "Mołdawia", "995": "Gruzja", "374": "Armenia",
      "994": "Azerbejdżan", "90": "Turcja", "972": "Izrael", "971": "ZEA", "86": "Chiny", "91": "Indie",
      "998": "Uzbekistan", "996": "Kirgistan", "992": "Tadżykistan", "993": "Turkmenistan", "46": "Szwecja",
      "47": "Norwegia", "45": "Dania", "358": "Finlandia", "353": "Irlandia", "41": "Szwajcaria", "351": "Portugalia",
      "30": "Grecja", "385": "Chorwacja", "381": "Serbia", "386": "Słowenia", "387": "Bośnia i Hercegowina",
      "355": "Albania", "389": "Macedonia Płn.", "382": "Czarnogóra", "61": "Australia", "81": "Japonia", "82": "Korea Płd."}
PL_MOBILE = ("45", "50", "51", "53", "57", "60", "66", "69", "72", "73", "78", "79", "88")


def phonescope(numer: str, kraj: str = "48") -> dict:
    digits = re.sub(r"[^\d+]", "", numer)
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if not digits.startswith("+"):
        digits = "+" + kraj + digits.lstrip("0") if len(digits.lstrip("0")) <= 10 else "+" + digits
    d = digits[1:]
    cc = next((c for n in (3, 2, 1) if (c := d[:n]) in CC), None)
    if not cc:
        raise ValueError(f"Nie rozpoznano kodu kraju w {numer!r}")
    nsn = d[len(cc):]
    info = {"numer": "+" + d, "kraj": CC[cc], "kod kraju": "+" + cc, "numer krajowy": nsn}
    if cc == "48":
        info["długość poprawna"] = "tak" if len(nsn) == 9 else f"NIE ({len(nsn)} cyfr, oczekiwano 9)"
        if nsn[:2] in PL_MOBILE:
            info["typ"] = "komórkowy (zakres przydzielony pierwotnie operatorom mobilnym; numer mógł zostać przeniesiony)"
        elif nsn[:2] in ("70",):
            info["typ"] = "usługi o podwyższonej opłacie (700)"
        elif nsn[:3] in ("800", "801", "804"):
            info["typ"] = "infolinia (800/801)"
        else:
            info["typ"] = f"stacjonarny lub VoIP (strefa {nsn[:2]})"
    fmt = [("E.164", "+" + d), ("międzynarodowy z 00", "00" + d), ("krajowy", nsn),
           ("z odstępami", f"+{cc} " + " ".join(nsn[i:i + 3] for i in range(0, len(nsn), 3))),
           ("z myślnikami", f"+{cc}-" + "-".join(nsn[i:i + 3] for i in range(0, len(nsn), 3))),
           ("krajowy z odstępami", " ".join(nsn[i:i + 3] for i in range(0, len(nsn), 3)))]
    rows = [{"rodzaj": "format", "nazwa": a, "wartość / odnośnik": b} for a, b in fmt]
    links = [("WhatsApp", f"https://wa.me/{d}"), ("Telegram", f"https://t.me/+{d}"),
             ("Viber", f"viber://chat?number=%2B{d}"), ("Signal", f"https://signal.me/#p/+{d}"),
             ("Google (warianty)", "https://www.google.com/search?q=" + q(" OR ".join(f'"{v}"' for _, v in fmt[:4]))),
             ("Bing", "https://www.bing.com/search?q=" + q(f'"{nsn}"')),
             ("Yandex", "https://yandex.com/search/?text=" + q(f'"{nsn}"'))]
    if cc == "48":
        links += [("kto dzwonił: nieznanynumer.pl", f"https://www.nieznanynumer.pl/Numer/{nsn}"),
                  ("kto dzwonił: ktozadzwonil.pl", f"https://www.ktozadzwonil.pl/numer/{nsn}"),
                  ("tellows PL", f"https://www.tellows.pl/num/{nsn}"),
                  ("UKE: przydział numeracji", "https://numeracja.uke.gov.pl/pl/pstn_numbers"),
                  ("OLX (ogłoszenia z numerem)", "https://www.google.com/search?q=" + q(f'site:olx.pl "{nsn}"'))]
    elif cc in ("7", "380", "375"):
        links += [("GetContact (aplikacja)", "https://getcontact.com/"),
                  ("Yandex (cyrylica)", "https://yandex.ru/search/?text=" + q(f'"{nsn}"'))]
    rows += [{"rodzaj": "odnośnik", "nazwa": a, "wartość / odnośnik": b} for a, b in links]
    return {**info, "wyniki": rows}


# ================================================================== MailScope
DISPOSABLE = {"mailinator.com", "10minutemail.com", "guerrillamail.com", "temp-mail.org", "yopmail.com", "trashmail.com",
              "getnada.com", "dispostable.com", "sharklasers.com", "maildrop.cc", "tempmail.dev", "minuteinbox.com",
              "throwawaymail.com", "mohmal.com", "emailondeck.com", "fakeinbox.com", "spamgourmet.com", "mailnesia.com"}


def mailscope(email_: str = "", **kw) -> dict:
    addr = (email_ or kw.get("email", "")).strip().lower()
    m = re.fullmatch(r"([^@\s]+)@([a-z0-9.-]+\.[a-z]{2,})", addr)
    if not m:
        raise ValueError(f"Niepoprawny adres: {addr!r}")
    local, dom = m.groups()
    rows = []

    def add(src, field, val):
        if val not in (None, "", []):
            rows.append({"źródło": src, "pole": field, "wartość": ", ".join(map(str, val)) if isinstance(val, list) else str(val)})

    try:
        mx = doh(dom, "MX")
        add("DNS", "MX", mx or "BRAK — domena nie przyjmuje poczty")
        txt = doh(dom, "TXT")
        add("DNS", "SPF", [t for t in txt if t.lower().startswith("v=spf1")] or "brak SPF")
        dm = [t for t in doh("_dmarc." + dom, "TXT") if t.lower().startswith("v=dmarc1")]
        add("DNS", "DMARC", dm or "brak DMARC")
        provider = next((p for k, p in (("google", "Google Workspace / Gmail"), ("outlook", "Microsoft 365"),
                                        ("protection.outlook", "Microsoft 365"), ("wp.pl", "Wirtualna Polska"),
                                        ("onet", "Onet / Ring"), ("interia", "Interia"), ("o2.pl", "o2 / WP"),
                                        ("zoho", "Zoho"), ("protonmail", "Proton"), ("yandex", "Yandex"), ("mail.ru", "Mail.ru"))
                         if any(k in x.lower() for x in mx)), None)
        add("DNS", "dostawca poczty (z MX)", provider or "nie rozpoznano / własny serwer")
    except Exception as e:
        add("DNS", "błąd", str(e))
    add("analiza", "domena jednorazowa", "TAK" if dom in DISPOSABLE else "nie (wg listy wbudowanej)")
    add("analiza", "adres funkcyjny", "tak" if local.split("+")[0] in FUNCTIONAL else "nie")
    if "+" in local:
        add("analiza", "alias plus", f"adres bazowy: {local.split('+')[0]}@{dom}")
    if dom in ("gmail.com", "googlemail.com"):
        add("analiza", "Gmail ignoruje kropki", f"adres kanoniczny: {local.split('+')[0].replace('.', '')}@gmail.com")
    gh = hashlib.md5(addr.encode()).hexdigest()
    try:
        st, _, _ = request(f"https://www.gravatar.com/avatar/{gh}?d=404", "HEAD", timeout=10)
        add("Gravatar", "awatar", f"TAK: https://www.gravatar.com/avatar/{gh}?s=400" if st == 200 else "brak")
        if st == 200:
            add("Gravatar", "profil", f"https://gravatar.com/{gh}")
    except Exception as e:
        add("Gravatar", "błąd", str(e))
    for name, url in (("Google", "https://www.google.com/search?q=" + q(f'"{addr}"')),
                      ("Bing", "https://www.bing.com/search?q=" + q(f'"{addr}"')),
                      ("DuckDuckGo", "https://duckduckgo.com/?q=" + q(f'"{addr}"')),
                      ("Have I Been Pwned (ręcznie)", "https://haveibeenpwned.com/"),
                      ("Epieos (ręcznie)", "https://epieos.com/?q=" + q(addr)),
                      ("Intelligence X", "https://intelx.io/?s=" + q(addr)),
                      ("adresy w domenie (Google)", "https://www.google.com/search?q=" + q(f'"@{dom}"')),
                      ("GitHub (commity)", "https://github.com/search?type=commits&q=" + q(f"author-email:{addr}"))):
        add("odnośnik", name, url)
    return {"adres": addr, "domena": dom, "wyniki": rows}


# ================================================================== Stamp (nagłówki e-mail)
_IP = re.compile(r"\[?((?:\d{1,3}\.){3}\d{1,3}|[0-9a-fA-F:]{6,}:[0-9a-fA-F]{1,4})\]?")


def stamp(plik: str) -> dict:
    raw = input_file(plik).read_bytes()
    msg = email.message_from_bytes(raw, policy=email.policy.compat32)
    rows, rel = [], []

    def add(sec, field, val):
        if val not in (None, "", []):
            rows.append({"sekcja": sec, "pole": field, "wartość": str(val)})

    for h in ("From", "Sender", "Reply-To", "Return-Path", "To", "Cc", "Subject", "Date", "Message-ID", "In-Reply-To",
              "References", "X-Mailer", "User-Agent", "X-Originating-IP", "X-Sender-IP", "Thread-Topic", "Thread-Index",
              "X-MS-Exchange-Organization-AuthSource", "X-Google-Smtp-Source"):
        for v in msg.get_all(h) or []:
            add("nagłówki", h, " ".join(str(v).split()))
    frm = email.utils.parseaddr(msg.get("From", ""))[1].lower()
    fdom = frm.split("@")[-1] if "@" in frm else ""
    warn = []
    for h in ("Reply-To", "Return-Path", "Sender"):
        a = email.utils.parseaddr(msg.get(h, ""))[1].lower()
        if a and "@" in a and fdom and a.split("@")[-1] != fdom:
            warn.append(f"{h} w innej domenie niż From ({a.split('@')[-1]} ≠ {fdom})")
    mid = msg.get("Message-ID", "")
    mdom = mid.strip("<> ").split("@")[-1] if "@" in mid else ""
    if mdom and fdom and not mdom.endswith(fdom) and not fdom.endswith(mdom):
        add("ostrzeżenia", "Message-ID", f"domena identyfikatora ({mdom}) inna niż nadawcy ({fdom}) — typowe dla zewnętrznych bramek, sprawdź")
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
            delay = f" · +{dt:.0f} s" + (" (UWAGA: czas cofa się)" if dt < -60 else "")
        prev_t = t or prev_t
        add("trasa", f"skok {i}", f"{frm_h.group(1) if frm_h else '?'} → {by_h.group(1) if by_h else '?'}"
            f"{' · IP ' + ', '.join(ips) if ips else ''}{' · ' + t.astimezone(timezone.utc).isoformat() if t else ''}{delay}")
        for ip in ips:
            rel.append({"od": frm_h.group(1) if frm_h else "?", "relacja": "adres IP", "do": ip, "źródło": "Received"})
    if hops:
        first_ips = [x for x in _IP.findall(" ".join(hops[0].split())) if _valid_ip(x) and not ipaddress.ip_address(x).is_private]
        add("trasa", "pierwszy publiczny adres", ", ".join(first_ips) or "brak (ukryty przez dostawcę)")
    for v in msg.get_all("Authentication-Results") or []:
        v1 = " ".join(v.split())
        for mech in ("spf", "dkim", "dmarc", "arc"):
            mm = re.search(rf"\b{mech}=(\w+)", v1)
            if mm:
                add("uwierzytelnienie", mech.upper(), mm.group(1) + ("" if mm.group(1) == "pass" else "  ← NIE pass"))
    for v in msg.get_all("DKIM-Signature") or []:
        v1 = " ".join(v.split())
        d = re.search(r"\bd=([^;\s]+)", v1)
        s = re.search(r"\bs=([^;\s]+)", v1)
        tt = re.search(r"\bt=(\d+)", v1)
        add("DKIM", "podpis", f"domena {d.group(1) if d else '?'}, selektor {s.group(1) if s else '?'}"
            + (f", czas podpisu {__import__('datetime').datetime.fromtimestamp(int(tt.group(1)), timezone.utc).isoformat()}" if tt else ""))
        if d and fdom and not fdom.endswith(d.group(1)) and not d.group(1).endswith(fdom):
            warn.append(f"DKIM podpisany przez {d.group(1)}, nadawca {fdom}")
    for v in msg.get_all("ARC-Seal") or []:
        add("ARC", "pieczęć", " ".join(v.split())[:160])
    date = msg.get("Date")
    if date and prev_t:
        try:
            dd = email.utils.parsedate_to_datetime(date)
            diff = (prev_t - dd).total_seconds()
            add("czas", "Date vs ostatni Received", f"{diff:+.0f} s" + ("  ← nietypowo duża różnica" if abs(diff) > 3600 else ""))
        except (TypeError, ValueError):
            pass
    for w in warn:
        add("ostrzeżenia", "niespójność", w)
    parts = [(p.get_content_type(), p.get_filename()) for p in msg.walk() if not p.is_multipart()]
    for ct, fn in parts:
        add("treść", "część MIME", f"{ct}{' · ' + fn if fn else ''}")
    return {"nadawca": frm, "temat": msg.get("Subject", ""), "skoków": len(hops), "ostrzeżeń": len(warn) +
            sum(1 for r in rows if r["sekcja"] == "ostrzeżenia"), "wyniki": rows, "relations": rel}


def _valid_ip(x: str) -> bool:
    try:
        ipaddress.ip_address(x)
        return True
    except ValueError:
        return False


# ================================================================== Bazar
BAZAR = [
    ("Polska", "OLX.pl", "https://www.olx.pl/oferty/q-{dash}/?search%5Border%5D=created_at:desc"),
    ("Polska", "Allegro", "https://allegro.pl/listing?string={q}&order=n"),
    ("Polska", "Allegro Lokalnie", "https://allegrolokalnie.pl/oferty/q/{dash}"),
    ("Polska", "Bazoš.pl", "https://www.bazos.pl/search.php?hledat={q}"),
    ("Polska", "Vinted.pl", "https://www.vinted.pl/catalog?search_text={q}&order=newest_first"),
    ("Polska", "Sprzedajemy.pl", "https://sprzedajemy.pl/szukaj?inp_text%5Bv%5D={q}"),
    ("Polska", "Gratka", "https://gratka.pl/szukaj?q={q}"),
    ("Polska", "OTOMOTO", "https://www.otomoto.pl/osobowe/q-{dash}"),
    ("Polska", "Facebook Marketplace", "https://www.facebook.com/marketplace/search/?query={q}"),
    ("Wschód", "OLX.ua", "https://www.olx.ua/uk/list/q-{dash}/"),
    ("Wschód", "OLX.kz", "https://www.olx.kz/list/q-{dash}/"),
    ("Wschód", "OLX.uz", "https://www.olx.uz/list/q-{dash}/"),
    ("Wschód", "Kufar.by", "https://www.kufar.by/l?query={q}"),
    ("Wschód", "Avito", "https://www.avito.ru/rossiya?q={q}"),
    ("Świat", "Marktplaats.nl", "https://www.marktplaats.nl/q/{dash}/"),
    ("Świat", "2dehands.be", "https://www.2dehands.be/q/{dash}/"),
    ("Świat", "Bazoš.cz", "https://www.bazos.cz/search.php?hledat={q}"),
    ("Świat", "Bazoš.sk", "https://www.bazos.sk/search.php?hledat={q}"),
    ("Świat", "Kleinanzeigen.de", "https://www.kleinanzeigen.de/s-{dash}/k0"),
    ("Świat", "eBay (od najnowszych)", "https://www.ebay.com/sch/i.html?_sop=10&_nkw={q}"),
    ("Świat", "Google: ogłoszenia", "https://www.google.com/search?q={q}+ogłoszenie+OR+sprzedam&tbs=qdr:m"),
]


def bazar(fraza: str) -> dict:
    dash = re.sub(r"\s+", "-", fraza.strip().lower())
    rows = [{"region": r, "serwis": n, "url": u.replace("{q}", q(fraza)).replace("{dash}", qp(dash))} for r, n, u in BAZAR]
    return {"fraza": fraza, "serwisów": len(rows), "uwaga": "obserwacja nowych ogłoszeń (powiadomienia) w planie KM4",
            "wyniki": rows}
