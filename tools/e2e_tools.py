"""Test end-to-end: każde narzędzie wbudowane przez Runner (sprawa e2e), potem host (case.graph, log.verify) i raport.
Uruchom: python tools/e2e_tools.py   (wymaga sieci; wynik: tabela Markdown na stdout + e2e_wynik.json)"""
from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"
TMP = Path(tempfile.mkdtemp(prefix="akita-e2e-"))

eml = TMP / "test.eml"
eml.write_bytes(b"Received: from mx.evil.example (mx.evil.example [203.0.113.5]) by mx.google.com; Tue, 29 Dec 2026 10:00:05 +0000\r\n"
                b"Received: from pc (unknown [198.51.100.7]) by mx.evil.example; Tue, 29 Dec 2026 10:00:00 +0000\r\n"
                b"From: Bank <alert@bank.pl>\r\nReply-To: x@evil.example\r\nSubject: test\r\nMessage-ID: <1@evil.example>\r\n\r\nbody")
jpg = TMP / "gps.jpg"
sys.path.insert(0, str(ENGINE))
from tests.test_builtin_tools import Media  # noqa: E402
jpg.write_bytes(Media._jpeg_with_gps(None))
txt = TMP / "dane.txt"
txt.write_text("PESEL 44051401359, NIP 526-025-02-74, IBAN PL61109010140000071219812874, kontakt jan@wp.pl", encoding="utf-8")

CASES = [
    ("multisearch", {"fraza": "Jan Kowalski"}), ("permutator", {"imie": "Anna", "nazwisko": "Żółć"}),
    ("translit", {"tekst": "Щербаков Дмитрий"}), ("phonescope", {"numer": "+48 601 234 567"}),
    ("mailscope", {"email": "kontakt@gov.pl"}), ("stamp", {"plik": str(eml)}), ("bazar", {"fraza": "rower"}),
    ("linkscope", {"url": "http://github.com"}), ("timelab", {"url": "uw.edu.pl"}), ("safecheck", {"domena": "pkobp.pl", "limit": "120"}),
    ("patternlab", {"plik": str(txt)}), ("myip", {}), ("traceroute", {"host": "wp.pl", "max_skokow": "20"}),
    ("registrypl", {"nip": "7740001454"}), ("corpscope", {"nazwa": "PKN ORLEN"}), ("chainlab", {"adres": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"}),
    ("geoconvert", {"wspolrzedne": "54°26'29.76\"N 18°33'36.36\"E"}), ("geoquery", {"wspolrzedne": "54.4416,18.5601", "tagi": "amenity=pharmacy", "promien": "800"}),
    ("gnomon", {"wspolrzedne": "52.2297,21.0122", "czas": "2026-12-21T12:00:00+01:00"}), ("eter", {"mcc": "260", "mnc": "2", "lac": "58140", "cid": "10351"}),
    ("radar", {"wspolrzedne": "52.17,20.97", "promien_km": "60"}), ("spectrum", {"czestotliwosc": "446.00625 MHz"}),
    ("guardian", {"wspolrzedne": "52.2297,21.0122", "promien": "1500"}), ("raylab", {"punkty": "52.20,20.90@60;52.20,21.10@300;52.30,21.00@180"}),
    ("filelab", {"plik": str(jpg)}), ("lenslab", {"url": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg"}),
    ("factlab", {"fraza": "5G koronawirus"}), ("ipscope", {"trop": "wp.pl"}), ("report", {}),
]


def akita(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "akita.cli", *args], cwd=ENGINE, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})


def main() -> int:
    r = akita("case", "new", f"E2E beta {time.strftime('%Y%m%d-%H%M%S')}")
    print(r.stdout.strip().splitlines()[0] if r.stdout else r.stderr)
    out, fails = [], 0
    for tool, params in CASES:
        args = ["--json", "tool", "run", tool] + sum((["-p", f"{k}={v}"] for k, v in params.items()), [])
        t0 = time.time()
        p = akita(*args)
        dt = time.time() - t0
        status, rows, rels, note = "?", 0, 0, ""
        try:
            j = json.loads(p.stdout[p.stdout.index("{"):]) if "{" in p.stdout else {}
            status = j.get("status", "?")
            res = Path(j["out"]) / ("raport.json" if tool == "ipscope" else "wynik.json")
            w = json.loads(res.read_text(encoding="utf-8")) if res.is_file() else {}
            rows = len(w.get("wyniki") or w.get("findings") or [])
            rels = len(w.get("relations") or [])
            scal = [f"{k}={v}" for k, v in w.items() if isinstance(v, (str, int, float)) and k not in ("wyniki", "findings")][:2]
            note = "; ".join(scal)[:110]
        except Exception as e:
            note = f"{e} {p.stderr[-200:]}"
        ok = status == "done" and (rows > 0 or tool == "report")
        fails += not ok
        out.append({"narzędzie": tool, "status": status, "wierszy": rows, "relacji": rels, "s": round(dt, 1), "ok": ok, "uwagi": note})
        print(f"{'OK ' if ok else 'BŁĄD'} {tool:12} {status:8} wierszy={rows:<4} relacji={rels:<4} {dt:5.1f}s  {note}", flush=True)
    sys.path.insert(0, str(ENGINE))
    from akita.core import Engine
    from akita.host import dispatch
    eng = Engine()
    g = dispatch(eng, "case.graph", {})
    v = dispatch(eng, "log.verify", {})
    ev = dispatch(eng, "evidence.verify", {})
    eng.close()
    print(f"\ncase.graph: {len(g['nodes'])} węzłów, {len(g['edges'])} krawędzi; log.verify ok={v.get('ok')}; evidence.verify ok={ev.get('ok')}")
    (ROOT / "e2e_wynik.json").write_text(json.dumps({"narzedzia": out, "graf": {"wezly": len(g["nodes"]), "krawedzie": len(g["edges"])},
                                                     "log_ok": v.get("ok"), "dowody_ok": ev.get("ok")}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nWynik: {len(CASES) - fails}/{len(CASES)} narzędzi OK")
    return 1 if fails or not v.get("ok") or not ev.get("ok") else 0


if __name__ == "__main__":
    sys.exit(main())
