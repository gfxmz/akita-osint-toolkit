import json, pathlib
P = pathlib.Path("engine/akita/tools.json")
d = json.loads(P.read_text(encoding="utf-8"))
T = d["tools"]
EMAIL = r"^[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}$"
USER = r"^[A-Za-z0-9._-]{1,64}$"
DOM = r"^(?=.{1,253}$)([A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}$"
URL = r"^https?://[^\s\"'<>]{3,2000}$"
def tool(id, title, group, pkg, ver, lic, home, params, argv, desc, extras=None, stdout_file=None, routes=None, timeout=900, **kw):
    t = {"title": title, "group": group, "description": desc + " Źródło: awesome-osint-repos (licencja " + lic + ").",
         "pypi": {"package": pkg, "version": ver}, "version": ver, "license": lic, "homepage": home,
         "params": params, "argv": argv, "network": "direct", "timeout": timeout}
    if extras: t["pypi"]["extras"] = extras
    if stdout_file: t["stdout_file"] = stdout_file
    if routes: t["routes"] = routes
    t.update(kw); T[id] = t
p = lambda n, l, pat, req=True, **k: dict(name=n, label=l, pattern=pat, required=req, **k)
B = "{venv_bin}/"
tool("holehe","Holehe — e-mail zarejestrowany w serwisach","Tożsamość","holehe","1.61","GPL-3.0","https://github.com/megadose/holehe",
     [p("email","adres e-mail",EMAIL)],[B+"holehe","{email}","--only-used","--no-color","--no-clear","-C"],
     "Sprawdza ponad 120 serwisów (reset hasła/rejestracja) bez powiadamiania właściciela. Wynik CSV w katalogu zadania.")
tool("socialscan","Socialscan — dostępność e-maila/loginu","Tożsamość","socialscan","2.0.1","MPL-2.0","https://github.com/iojw/socialscan",
     [p("zapytanie","e-mail lub nazwa użytkownika",r"^[A-Za-z0-9._%+@-]{1,254}$")],[B+"socialscan","{zapytanie}","--json","{out}/wynik_socialscan.json"],
     "Szybkie sprawdzenie zajętości e-maila lub loginu w popularnych serwisach.")
tool("ignorant","Ignorant — numer telefonu w serwisach","Tożsamość","ignorant","1.2","GPL-3.0","https://github.com/megadose/ignorant",
     [p("kierunkowy","kod kraju (bez +)",r"^[0-9]{1,4}$",default="48"),p("numer","numer (bez kodu kraju)",r"^[0-9]{5,15}$")],
     [B+"ignorant","{kierunkowy}","{numer}","--only-used","--no-color","--no-clear"],"Sprawdza, czy numer jest powiązany z kontami (Amazon, Instagram, Snapchat).",
     stdout_file="wynik_ignorant.txt")
tool("user-scanner","User-scanner — login/e-mail w ~100 serwisach","Tożsamość","user-scanner","1.5.2.8","MIT","https://github.com/kaifcodec/user-scanner",
     [p("login","nazwa użytkownika",USER)],[B+"user-scanner","-u","{login}","-f","json","-o","{out}/wynik_user_scanner.json"],
     "Sprawdza dostępność nazwy użytkownika z podziałem na kategorie serwisów.")
tool("linkook","Linkook — powiązane konta (graf)","Tożsamość","linkook","1.1.3","MIT","https://github.com/JackJuly/linkook",
     [p("login","nazwa użytkownika",USER)],[B+"linkook","{login}","--no-color","--concise"],
     "Wyszukuje konta i podąża za linkami między profilami, odkrywając kolejne tożsamości.",stdout_file="wynik_linkook.txt")
tool("socid","socid-extractor — identyfikatory z profilu","Tożsamość","socid-extractor","0.1.2","GPL-3.0","https://github.com/soxoj/socid-extractor",
     [p("url","adres profilu",URL)],[B+"socid_extractor","--url","{url}","--json"],
     "Wyciąga z publicznej strony profilu identyfikatory (uid, daty utworzenia, powiązane konta).",stdout_file="wynik_socid.json",timeout=120)
tool("dnstwist","dnstwist — domeny-sobowtóry (phishing)","Infrastruktura","dnstwist","20250130","Apache-2.0","https://github.com/elceef/dnstwist",
     [p("domena","domena",DOM)],[B+"dnstwist","-r","-f","json","-t","32","{domena}"],
     "Generuje permutacje domeny (typosquatting, homoglify) i sprawdza, które są zarejestrowane.",stdout_file="wynik_dnstwist.json")
tool("puncia","Puncia — subdomeny (Subdomain Center)","Infrastruktura","puncia","0.42","MIT","https://github.com/ARPSyndicate/puncia",
     [p("domena","domena",DOM)],[B+"puncia","subdomain","{domena}","{out}/wynik_puncia.json"],"Pasywne wyliczanie subdomen z bazy Subdomain Center / Exploit Observer.")
tool("waymore","Waymore — archiwalne URL-e domeny","Infrastruktura","waymore","9.1","MIT","https://github.com/xnl-h4ck3r/waymore",
     [p("domena","domena",DOM)],[B+"waymore","-i","{domena}","-mode","U","-oU","{out}/wynik_waymore.txt"],
     "Zbiera adresy URL z Wayback Machine, Common Crawl, AlienVault OTX i URLScan.",timeout=3600)
tool("trafilatura","Trafilatura — czysty tekst i metadane strony","Strony WWW","trafilatura","2.4.0","Apache-2.0","https://github.com/adbar/trafilatura",
     [p("url","adres strony",URL)],[B+"trafilatura","-u","{url}","--json","--with-metadata"],
     "Ekstrakcja treści głównej, autora, daty i metadanych – materiał do analizy tekstu.",stdout_file="wynik_trafilatura.json",timeout=180)
tool("markitdown","MarkItDown — dokument do Markdown","Media i pliki","markitdown","0.1.10","MIT","https://github.com/microsoft/markitdown",
     [p("plik","ścieżka pliku (PDF, DOCX, PPTX, XLSX, HTML)",r"^[^\"<>|?*]{1,400}$")],[B+"markitdown","{plik}","-o","{out}/wynik.md"],
     "Konwertuje dokumenty biurowe i PDF do Markdown do dalszej analizy.",extras="pdf,docx,pptx,xlsx",network="none",timeout=300)
tool("gallery-dl","gallery-dl — metadane galerii/profilu","Media i pliki","gallery-dl","1.32.23","GPL-2.0","https://github.com/mikf/gallery-dl",
     [p("url","adres galerii lub profilu",URL)],[B+"gallery-dl","-j","{url}"],
     "Wypisuje metadane mediów z setek serwisów (bez pobierania plików).",stdout_file="wynik_gallerydl.json",timeout=600)
tool("shadowfinder","ShadowFinder — geolokacja z długości cienia","Geolokalizacja","shadowfinder","0.7.1","MIT","https://github.com/bellingcat/ShadowFinder",
     [p("obiekt","wysokość obiektu [m]",r"^[0-9]{1,4}(\.[0-9]{1,3})?$"),p("cien","długość cienia [m]",r"^[0-9]{1,4}(\.[0-9]{1,3})?$"),
      p("czas","data i czas UTC (RRRR-MM-DD GG:MM)",r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")],
     [B+"shadowfinder","find","{obiekt}","{cien}","{czas}","--output","{out}/shadowfinder.png"],
     "Bellingcat: mapa możliwych lokalizacji na podstawie wysokości obiektu, cienia i czasu.",network="none",timeout=600)
tool("onionsearch","OnionSearch — wyszukiwarki .onion","Darknet","onionsearch","1.3","GPL-3.0","https://github.com/megadose/OnionSearch",
     [p("fraza","fraza",r"^[^\"<>|]{1,200}$"),p("limit","limit stron na wyszukiwarkę",r"^[0-9]{1,3}$",False,default="3")],
     [B+"onionsearch","{fraza}","--proxy","127.0.0.1:9050","--limit","{limit}","--output","{out}/wynik_onionsearch.csv"],
     "Przeszukuje kilkanaście wyszukiwarek .onion. Wymaga lokalnego Tora (127.0.0.1:9050).",routes=["tor"],timeout=1800)
tool("tg-phone","Telegram — czy numer ma konto","Media społecznościowe","telegram-phone-number-checker","1.2.2","MIT","https://github.com/bellingcat/telegram-phone-number-checker",
     [p("numer","numer z kodem kraju (+48…)",r"^\+[0-9]{7,15}$")],[B+"telegram-phone-number-checker","--phone-numbers","{numer}","--output","{out}/wynik_tg.json"],
     "Bellingcat: sprawdza, czy numer jest powiązany z kontem Telegram (id, username).",secret_group="telegram",
     secrets=[{"name":"API_ID","required":True},{"name":"API_HASH","required":True},{"name":"PHONE_NUMBER","required":True}],routes=["direct"])
for k in ("maigret","sherlock"):
    T[k].pop("requires",None)
T["maigret"].update(pypi={"package":"maigret","version":"0.6.7"},version="0.6.7",license="MIT",homepage="https://github.com/soxoj/maigret")
T["maigret"]["argv"][0]="{venv_python}"
T["sherlock"].update(pypi={"package":"sherlock-project","version":"0.16.2"},version="0.16.2",license="MIT",homepage="https://github.com/sherlock-project/sherlock")
T["sherlock"]["argv"]=[a.replace("{python}","{venv_python}") if isinstance(a,str) else a for a in T["sherlock"]["argv"]]
P.write_text(json.dumps(d, ensure_ascii=False, indent=1)+"\n", encoding="utf-8")
print(len(T), T["sherlock"]["argv"])
