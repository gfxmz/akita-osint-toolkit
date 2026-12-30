"""Tool network routes: direct, proxy, tor, none.

Settings: %AKITA_HOME%/settings.json, e.g.
{
  "routes": {
    "tor":   "socks5h://127.0.0.1:9150",
    "proxy": "http://127.0.0.1:8080"
  }
}
By default tor = socks5h://127.0.0.1:9050 (Tor service), falling back to 9150 (Tor Browser).

For the tool process the route sets ALL_PROXY/HTTPS_PROXY/HTTP_PROXY (requests, curl, httpx) and
AKITA_PROXY (built-in AKITA tools support SOCKS5 with proxy-side name resolution).
Route "none" marks an offline tool and also points the proxy at a dead address to catch
accidental connections. This is not a firewall: a hard block requires Windows Firewall rules (planned).
"""
from __future__ import annotations

import json
import socket
from urllib.parse import urlparse

from .core import AkitaError, Paths

ROUTES = ("direct", "proxy", "tor", "none")
DEAD = "http://127.0.0.1:9"  # discard port: the connection is always refused


def settings() -> dict:
    f = Paths.resolve().home / "settings.json"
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
    """Returns the proxy URL for a route (None for direct). Checks that the proxy responds."""
    if route not in ROUTES:
        raise AkitaError(f"Unknown route: {route} (allowed: {', '.join(ROUTES)})")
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
        raise AkitaError("Tor is not responding (checked " + ", ".join(cands) + "). Start Tor Browser or the Tor "
                         "service, or set the address in settings.json → routes.tor")
    url = cfg.get("proxy")
    if not url:
        raise AkitaError("No proxy: set routes.proxy in %LOCALAPPDATA%\\AKITA\\settings.json")
    if not _reachable(url):
        raise AkitaError(f"Proxy is not responding: {url}")
    return url


def env_for(route: str) -> dict:
    url = resolve(route)
    if url is None:
        return {}
    env = {"AKITA_PROXY": url, "ALL_PROXY": url, "HTTPS_PROXY": url, "HTTP_PROXY": url,
           "all_proxy": url, "https_proxy": url, "http_proxy": url, "NO_PROXY": "", "no_proxy": ""}
    return env


# ------------------------------------------------------------------ SOCKS5 for built-in tools
def install_socks_from_env() -> None:
    """Called in akita.builtin: routes socket.create_connection through SOCKS5 (name resolved by the proxy)."""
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
                raise OSError("SOCKS5: the proxy rejected the authentication method")
            h = host.encode("idna")
            s.sendall(b"\x05\x01\x00\x03" + bytes([len(h)]) + h + port.to_bytes(2, "big"))
            rep = s.recv(4)
            if len(rep) < 4 or rep[1] != 0:
                raise OSError(f"SOCKS5: connection to {host}:{port} refused (code {rep[1] if len(rep) > 1 else '?'})")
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
        raise OSError("Proxied route: local DNS queries are blocked (DNS leak)")
    socket.getaddrinfo_original = socket.getaddrinfo
    os.environ["AKITA_DNS_BLOCKED"] = "1"
    socket.gethostbyname = no_dns
