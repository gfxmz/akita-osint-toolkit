"""Sekrety narzędzi (klucze API, sesje). Windows: Menedżer poświadczeń (CredWriteW/CredReadW),
cel `AKITA/<grupa>/<NAZWA>`. Inne systemy: plik JSON z prawami 0600 w AKITA_HOME (do czasu
integracji z Secret Service / Keychain w KM3). Wartości nigdy nie trafiają do LogVault ani do HUB."""
from __future__ import annotations

import json
import os
import re

from .core import AkitaError, Paths

PREFIX = "AKITA/"
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def _target(group: str, name: str) -> str:
    if not NAME_RE.fullmatch(group) or not NAME_RE.fullmatch(name):
        raise AkitaError("Nazwa grupy/sekretu: litery, cyfry, _ . - (do 64 znaków)")
    return f"{PREFIX}{group}/{name}"


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class _FILETIME(ctypes.Structure):
        _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

    class _CRED(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                    ("Comment", wintypes.LPWSTR), ("LastWritten", _FILETIME),
                    ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                    ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
                    ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]

    _adv = ctypes.WinDLL("advapi32", use_last_error=True)
    _PC = ctypes.POINTER(_CRED)
    _adv.CredWriteW.argtypes = [_PC, wintypes.DWORD]
    _adv.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(_PC)]
    _adv.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
    _adv.CredEnumerateW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                    ctypes.POINTER(ctypes.POINTER(_PC))]
    _adv.CredFree.argtypes = [ctypes.c_void_p]

    def _set(target: str, value: str) -> None:
        blob = value.encode("utf-8")
        buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        c = _CRED(Type=1, TargetName=target, CredentialBlobSize=len(blob),
                  CredentialBlob=ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)), Persist=2, UserName="akita")
        if not _adv.CredWriteW(ctypes.byref(c), 0):
            raise AkitaError(f"CredWriteW: błąd {ctypes.get_last_error()}")

    def _get(target: str) -> str | None:
        p = _PC()
        if not _adv.CredReadW(target, 1, 0, ctypes.byref(p)):
            return None
        try:
            c = p.contents
            return bytes(c.CredentialBlob[:c.CredentialBlobSize]).decode("utf-8")
        finally:
            _adv.CredFree(p)

    def _del(target: str) -> bool:
        return bool(_adv.CredDeleteW(target, 1, 0))

    def _list() -> list[str]:
        n, arr = wintypes.DWORD(), ctypes.POINTER(_PC)()
        if not _adv.CredEnumerateW(PREFIX + "*", 0, ctypes.byref(n), ctypes.byref(arr)):
            return []
        try:
            return sorted(arr[i].contents.TargetName for i in range(n.value))
        finally:
            _adv.CredFree(arr)
else:
    def _file():
        return Paths.resolve().home / "sekrety.json"

    def _load() -> dict:
        try:
            return json.loads(_file().read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def _save(d: dict) -> None:
        f = _file()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(d), encoding="utf-8")
        f.chmod(0o600)

    def _set(target, value):
        d = _load(); d[target] = value; _save(d)

    def _get(target):
        return _load().get(target)

    def _del(target):
        d = _load(); ok = d.pop(target, None) is not None; _save(d); return ok

    def _list():
        return sorted(_load())


def set_secret(group: str, name: str, value: str) -> dict:
    if not value:
        raise AkitaError("Pusta wartość sekretu")
    _set(_target(group, name), value)
    return {"group": group, "name": name, "stored": True}


def get_secret(group: str, name: str) -> str | None:
    return _get(_target(group, name))


def delete_secret(group: str, name: str) -> dict:
    return {"group": group, "name": name, "deleted": _del(_target(group, name))}


def list_secrets() -> list[dict]:
    out = []
    for t in _list():
        g, _, n = t[len(PREFIX):].partition("/")
        out.append({"group": g, "name": n})
    return out
