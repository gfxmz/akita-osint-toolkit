"""Wspólne funkcje narzędzi wbudowanych: HTTP (z obsługą trasy proxy/Tor), DoH, kodowanie URL, pliki."""
from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0 AKITA/0.1"
TIMEOUT = 20
DATA = Path(__file__).resolve().parents[1] / "data"


def opener(redirects: bool = True):
    ctx = ssl.create_default_context()
    handlers: list = [urllib.request.HTTPSHandler(context=ctx)]
    if os.environ.get("AKITA_PROXY", "").startswith("socks5"):
        handlers.append(urllib.request.ProxyHandler({}))
    if not redirects:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers)


def request(url: str, method: str = "GET", data: bytes | None = None, headers: dict | None = None,
            timeout: int = TIMEOUT, redirects: bool = True, limit: int = 10_000_000):
    """Zwraca (status, nagłówki, treść). Błędy HTTP nie są wyjątkami."""
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    try:
        with opener(redirects).open(req, timeout=timeout) as r:
            body = r.read(limit) if method != "HEAD" else b""
            if body and (r.headers.get("Content-Encoding") or "").lower() == "gzip":
                import gzip
                body = gzip.decompress(body)
            return r.status, dict(r.headers.items()), body
    except urllib.error.HTTPError as e:
        try:
            body = e.read(200_000)
        except Exception:
            body = b""
        return e.code, dict(e.headers.items()) if e.headers else {}, body


def get_json(url: str, headers: dict | None = None, timeout: int = TIMEOUT, data: dict | None = None):
    body = json.dumps(data).encode() if data is not None else None
    st, _, b = request(url, "POST" if body else "GET", body,
                       {"Accept": "application/json", **({"Content-Type": "application/json"} if body else {}),
                        **(headers or {})}, timeout)
    if st == 404:
        return None
    if st >= 400:
        raise RuntimeError(f"HTTP {st} z {urllib.parse.urlsplit(url).netloc}: {b[:200].decode('utf-8', 'replace')}")
    return json.loads(b or b"null")


def q(s: str) -> str:
    return urllib.parse.quote_plus(s)


def qp(s: str) -> str:
    return urllib.parse.quote(s, safe="")


def data(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def doh(name: str, rtype: str) -> list[str]:
    from ..ipscope import doh as _doh
    return _doh(name, rtype)


def input_file(path: str) -> Path:
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"Nie ma pliku: {path}")
    return p
