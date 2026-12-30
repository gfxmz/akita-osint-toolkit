"""RFC 3161 timestamps (Time-Stamp Protocol) for evidence and the LogVault head.

- The TimeStampReq is built in DER without dependencies (SHA-256, nonce, certReq=TRUE).
- The response (.tsr) is stored as evidence; LogVault gets a `stamp` entry with target, TSA, time and verification result.
- Verification:
  * always: PKI status = granted, target digest and nonce present in the response, genTime read;
  * cryptographically (TSA signature and certificate chain) when OpenSSL is available (e.g. from Git for Windows):
    `openssl ts -verify` with the TSA CA certificates stored in %AKITA_HOME%/tsa/<name>/.
On the Tor route the request goes through SOCKS (akita.net), because urllib uses socket.create_connection.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets as _rnd
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from .core import AkitaError, Engine, Paths, now

TSAS = {
    "freetsa": {"url": "https://freetsa.org/tsr",
                "certs": ["https://freetsa.org/files/cacert.pem", "https://freetsa.org/files/tsa.crt"]},
    "digicert": {"url": "http://timestamp.digicert.com", "certs": []},
    "sectigo": {"url": "http://timestamp.sectigo.com", "certs": []},
}
SHA256_OID = bytes.fromhex("0609608648016503040201")  # 2.16.840.1.101.3.4.2.1


# ------------------------------------------------------------------ DER
def _len(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag: int, body: bytes) -> bytes:
    return bytes([tag]) + _len(len(body)) + body


def _int(v: int) -> bytes:
    b = v.to_bytes((v.bit_length() + 8) // 8 or 1, "big")
    return _tlv(0x02, b)


def build_request(digest: bytes, nonce: int) -> bytes:
    alg = _tlv(0x30, SHA256_OID + b"\x05\x00")
    imprint = _tlv(0x30, alg + _tlv(0x04, digest))
    return _tlv(0x30, _int(1) + imprint + _int(nonce) + b"\x01\x01\xff")


def _read(buf: bytes, i: int) -> tuple[int, int, int]:
    """Returns (tag, content start, content end)."""
    tag = buf[i]
    n = buf[i + 1]
    j = i + 2
    if n & 0x80:
        k = n & 0x7F
        n = int.from_bytes(buf[j:j + k], "big")
        j += k
    return tag, j, j + n


def parse_response(tsr: bytes, digest: bytes, nonce: int) -> dict:
    tag, s, e = _read(tsr, 0)
    if tag != 0x30:
        raise AkitaError("The TSA response is not a DER structure")
    t2, s2, e2 = _read(tsr, s)          # PKIStatusInfo
    t3, s3, e3 = _read(tsr, s2)         # status INTEGER
    status = int.from_bytes(tsr[s3:e3], "big")
    if status not in (0, 1):
        raise AkitaError(f"The TSA refused the timestamp (PKIStatus={status})")
    if digest not in tsr:
        raise AkitaError("The TSA response does not contain the digest of the stamped object")
    if nonce.to_bytes((nonce.bit_length() + 8) // 8, "big") not in tsr:
        raise AkitaError("The TSA response does not contain the request nonce (possible substitution)")
    gen = None
    for m in re.finditer(rb"\x18([\x0f-\x20])(\d{14}(?:\.\d+)?Z)", tsr):
        if len(m.group(2)) == m.group(1)[0]:
            gen = m.group(2).decode()
            break
    if gen:
        gen = f"{gen[0:4]}-{gen[4:6]}-{gen[6:8]}T{gen[8:10]}:{gen[10:12]}:{gen[12:]}"
    return {"status": status, "gen_time": gen}


# ------------------------------------------------------------------ OpenSSL
def openssl() -> str | None:
    for c in (shutil.which("openssl"), r"C:\Program Files\Git\usr\bin\openssl.exe",
              r"C:\Program Files\Git\mingw64\bin\openssl.exe"):
        if c and Path(c).exists():
            return c
    return None


def _tsa_dir(name: str) -> Path:
    d = Paths.resolve().home / "tsa" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def _fetch(url: str, data: bytes | None = None, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": "AKITA/0.1", **({"Content-Type": "application/timestamp-query"} if data else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(2_000_000)


def ensure_certs(name: str) -> Path | None:
    cfg = TSAS.get(name, {})
    if not cfg.get("certs"):
        return None
    d = _tsa_dir(name)
    bundle = d / "ca-bundle.pem"
    if not bundle.exists():
        bundle.write_bytes(b"".join(_fetch(u) + b"\n" for u in cfg["certs"]))
    return bundle


def verify_crypto(tsr: Path, digest_hex: str, tsa: str) -> dict:
    exe = openssl()
    if not exe:
        return {"crypto": None, "detail": "OpenSSL not available — only structure, digest and nonce were verified"}
    try:
        bundle = ensure_certs(tsa)
    except OSError as e:
        return {"crypto": None, "detail": f"could not download TSA certificates: {e}"}
    if not bundle:
        return {"crypto": None, "detail": f"no CA certificates configured for {tsa}"}
    p = subprocess.run([exe, "ts", "-verify", "-digest", digest_hex, "-in", str(tsr), "-CAfile", str(bundle)],
                       capture_output=True, text=True)
    ok = p.returncode == 0 and "OK" in (p.stdout + p.stderr)
    return {"crypto": ok, "detail": (p.stdout + p.stderr).strip()[-500:]}


# ------------------------------------------------------------------ API
def stamp_digest(eng: Engine, digest_hex: str, label: str, tsa: str = "freetsa", case: str | None = None) -> dict:
    if tsa not in TSAS:
        raise AkitaError(f"Unknown TSA: {tsa} (available: {', '.join(TSAS)})")
    if not re.fullmatch(r"[0-9a-f]{64}", digest_hex):
        raise AkitaError("Expected a SHA-256 digest (64 hex characters)")
    from .net import install_socks_from_env
    install_socks_from_env()
    case = case or eng.current_case()
    digest = bytes.fromhex(digest_hex)
    nonce = _rnd.randbits(63) | (1 << 62)
    try:
        tsr = _fetch(TSAS[tsa]["url"], build_request(digest, nonce))
    except OSError as e:
        raise AkitaError(f"TSA {tsa} unavailable: {e}") from e
    info = parse_response(tsr, digest, nonce)
    with tempfile.TemporaryDirectory(prefix="akita-tsa-") as d:
        f = Path(d) / f"znacznik_{label}_{digest_hex[:16]}_{tsa}.tsr"
        f.write_bytes(tsr)
        crypto = verify_crypto(f, digest_hex, tsa)
        ev = eng.add_evidence(f, f"rfc3161:{tsa} for {digest_hex}", case)
    entry = eng.log("stamp", {"target_sha": digest_hex, "label": label, "tsa": tsa, "url": TSAS[tsa]["url"],
                              "gen_time": info["gen_time"], "crypto_verified": crypto["crypto"]},
                    case=case, tool="rfc3161", tool_version=tsa, result_sha=ev["sha256"])
    return {"target_sha": digest_hex, "label": label, "tsa": tsa, "gen_time": info["gen_time"], "tsr_sha": ev["sha256"],
            "crypto_verified": crypto["crypto"], "detail": crypto["detail"], "log_seq": entry["seq"]}


def stamp_log_head(eng: Engine, tsa: str = "freetsa") -> dict:
    v = eng.log_verify()
    if not v["ok"]:
        raise AkitaError("LogVault chain is broken — not stamping")
    return stamp_digest(eng, v["head"], "logvault-glowa", tsa)


def stamp_file(eng: Engine, path_or_sha: str, tsa: str = "freetsa") -> dict:
    if re.fullmatch(r"[0-9a-f]{64}", path_or_sha):
        return stamp_digest(eng, path_or_sha, "evidence", tsa)
    p = Path(path_or_sha)
    if not p.is_file():
        raise AkitaError(f"No such file: {p}")
    ev = eng.add_evidence(p, "file stamped with RFC 3161")
    return stamp_digest(eng, ev["sha256"], "file", tsa)


def list_stamps(eng: Engine, case: str | None = None) -> list[dict]:
    out = []
    for e in eng.log_entries(case):
        if e["action"] == "stamp":
            p = json.loads(e["params"])
            out.append({"seq": e["seq"], "ts": e["ts"], "case": e["case_slug"], "label": p.get("label"),
                        "target_sha": p.get("target_sha"), "tsa": p.get("tsa"), "gen_time": p.get("gen_time"),
                        "crypto_verified": p.get("crypto_verified"), "tsr_sha": e["result_sha"]})
    return out


def verify_all(eng: Engine, case: str | None = None) -> list[dict]:
    res = []
    for s in list_stamps(eng, case):
        blob = eng._blob(s["tsr_sha"])
        if not blob.exists():
            res.append({**s, "ok": False, "detail": "no .tsr file in the evidence store"})
            continue
        c = verify_crypto(blob, s["target_sha"], s["tsa"])
        has = bytes.fromhex(s["target_sha"]) in blob.read_bytes()
        res.append({**s, "ok": has and c["crypto"] is not False, "crypto": c["crypto"], "detail": c["detail"]})
    return res
