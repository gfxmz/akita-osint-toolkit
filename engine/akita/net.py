"""Trasy sieciowe narzędzi: direct, proxy, tor, none.

Ustawienia: %AKITA_HOME%/ustawienia.json, np.
{
  "routes": {
    "tor":   "socks5h://127.0.0.1:9150",
    "proxy": "http://127.0.0.1:8080"
  }
}
Domyślnie tor = socks5h://127.0.0.1:9050 (usługa Tor), a jeśli nie odpowiada: 9150 (Tor Browser).

Dla procesu narzędzia trasa ustawia ALL_PROXY/HTTPS_PROXY/HTTP_PROXY (requests, curl, httpx) oraz
AKITA_PROXY (wbudowane narzędzia AKITA obsługują SOCKS5 z rozwiązywaniem nazw po stronie proxy).
Trasa "none" oznacza narzędzie offline i dodatkowo ustawia proxy na nieistniejący adres, by wyłapać
przypadkowe połączenia. To nie jest firewall: twarda blokada wymaga reguł Windows Firewall (KM3).
"""
from __future__ import annotations

import json
import socket
from urllib.parse import urlparse

from .core import AkitaError, Paths

ROUTES = ("direct", "proxy", "tor", "none")
DEAD = "http://127.0.0.1:9"  # port discard: połączenie zawsze odrzucone


def settings() -> dict:
    f = Paths.resolve().home / "ustawienia.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _reachable(url: str, timeout: float = 2.0) -> bool:
    u = urlparse(url)
    try:
        with socket.create_connection((u.hostname, u.port or 1080), timeout=timeout):
            return True
    except OSError:
        return False


def resolve(route: str) -> str | None:
    """Zwraca URL proxy dla trasy (None dla direct). Sprawdza, czy proxy odpowiada."""
    if route not in ROUTES:
        raise AkitaError(f"Nieznana trasa: {route} (dozwolone: {', '.join(ROUTES)})")
    if route == "direct":
        return None
    if route == "none":
        return DEAD
    cfg = settings().get("routes", {})
    if route == "tor":
        cands = [cfg["tor"]] if cfg.get("tor") else ["socks5h://127.0.0.1:9050", "socks5h://127.0.0.1:9150"]
        for c in cands:
            if _reachable(c):
                return c
        raise AkitaError("Tor nie odpowiada (sprawdzono " + ", ".join(cands) + "). Uruchom Tor Browser lub usługę "
                         "Tor albo ustaw adres w ustawienia.json → routes.tor")
    url = cfg.get("proxy")
    if not url:
        raise AkitaError("Brak proxy: ustaw routes.proxy w %LOCALAPPDATA%\\AKITA\\ustawienia.json")
    if not _reachable(url):
        raise AkitaError(f"Proxy nie odpowiada: {url}")
    return url


def env_for(route: str) -> dict:
    url = resolve(route)
    if url is None:
        return {}
    env = {"AKITA_PROXY": url, "ALL_PROXY": url, "HTTPS_PROXY": url, "HTTP_PROXY": url,
           "all_proxy": url, "https_proxy": url, "http_proxy": url, "NO_PROXY": "", "no_proxy": ""}
    return env


# ------------------------------------------------------------------ SOCKS5 dla wbudowanych narzędzi
def install_socks_from_env() -> None:
    """Wywoływane w akita.builtin: kieruje socket.create_connection przez SOCKS5 (nazwa rozwiązywana przez proxy)."""
    import os
    url = os.environ.get("AKITA_PROXY")
    if not url or not url.startswith("socks5"):
        return
    u = urlparse(url)
    phost, pport = u.hostname, u.port or 1080
    orig = socket.create_connection

    def connect(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None, **kw):
        host, port = address[0], int(address[1])
        s = orig((phost, pport), timeout, source_address)
        try:
            s.sendall(b"\x05\x01\x00")
            if s.recv(2) != b"\x05\x00":
                raise OSError("SOCKS5: proxy odrzuciło metodę uwierzytelnienia")
            h = host.encode("idna")
            s.sendall(b"\x05\x01\x00\x03" + bytes([len(h)]) + h + port.to_bytes(2, "big"))
            rep = s.recv(4)
            if len(rep) < 4 or rep[1] != 0:
                raise OSError(f"SOCKS5: odmowa połączenia z {host}:{port} (kod {rep[1] if len(rep) > 1 else '?'})")
            skip = {1: 4, 4: 16}.get(rep[3])
            if skip is None:
                skip = s.recv(1)[0]
            s.recv(skip + 2)
            return s
        except Exception:
            s.close()
            raise

    socket.create_connection = connect

    def no_dns(*a, **k):
        raise OSError("Trasa przez proxy: lokalne zapytania DNS zablokowane (wyciek DNS)")
    socket.getaddrinfo_original = socket.getaddrinfo
    os.environ["AKITA_DNS_BLOCKED"] = "1"
    socket.gethostbyname = no_dns
