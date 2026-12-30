"""Wbudowane narzędzia AKITA (tylko biblioteka standardowa). Uruchamiane przez Runner jako
`python -m akita.builtin <narzędzie> <wartość>`; wynik: JSON na stdout."""
from __future__ import annotations

import json
import socket
import ssl
import sys
import urllib.parse
import urllib.request

UA = "AKITA/0.1 (+research; https://github.com/gfxmz)"
TIMEOUT = 20


def _opener():
    import os
    ctx = ssl.create_default_context()
    if os.environ.get("AKITA_PROXY", "").startswith("socks5"):
        # SOCKS obsługuje akita.net (patch socket.create_connection); urllib nie może sam dodawać proxy z env
        return urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))  # HTTP proxy z env (jeśli jest)


def _get(url: str, method: str = "GET") -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with _opener().open(req, timeout=TIMEOUT) as r:
            return r.status, dict(r.headers.items()), r.read(5_000_000) if method == "GET" else b""
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers.items()), e.read(200_000)


def dns(host: str) -> dict:
    import os
    if os.environ.get("AKITA_PROXY"):
        raise SystemExit("dns: zapytania DNS idą z tego komputera z pominięciem proxy/Tor; użyj trasy direct")
    res = {}
    for fam, name in ((socket.AF_INET, "A"), (socket.AF_INET6, "AAAA")):
        try:
            res[name] = sorted({i[4][0] for i in socket.getaddrinfo(host, None, fam)})
        except socket.gaierror as e:
            res[name] = {"error": str(e)}
    return {"host": host, "records": res}


def rdap(domain: str) -> dict:
    code, _, body = _get("https://rdap.org/domain/" + urllib.parse.quote(domain))
    data = json.loads(body or b"{}") if body else {}
    events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
    ents = [{"roles": e.get("roles"), "handle": e.get("handle")} for e in data.get("entities", [])]
    return {"domain": domain, "http": code, "status": data.get("status"), "events": events,
            "nameservers": [n.get("ldhName") for n in data.get("nameservers", [])],
            "entities": ents, "raw": data}


def headers(url: str) -> dict:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    code, h, _ = _get(url, "HEAD")
    return {"url": url, "http": code, "headers": h}


def crtsh(domain: str) -> dict:
    code, _, body = _get("https://crt.sh/?output=json&q=" + urllib.parse.quote("%." + domain))
    rows = json.loads(body) if code == 200 and body else []
    names = sorted({n.strip().lower() for r in rows for n in str(r.get("name_value", "")).split("\n") if n.strip()})
    return {"domain": domain, "http": code, "certificates": len(rows), "names": names}


TOOLS = {"dns": dns, "rdap": rdap, "headers": headers, "crtsh": crtsh}

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from .net import install_socks_from_env
    install_socks_from_env()
    name, value = sys.argv[1], sys.argv[2]
    print(json.dumps(TOOLS[name](value), ensure_ascii=False, indent=2))
