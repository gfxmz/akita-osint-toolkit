"""End-to-end test: every built-in tool through the Runner (an e2e case), then the host (case.graph, log.verify) and the report.
Run: python tools/e2e_tools.py   (needs network; output: a table on stdout + e2e_result.json)"""
from __future__ import annotations

import json
import os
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
txt = TMP / "data.txt"
txt.write_text("PESEL 44051401359, NIP 526-025-02-74, IBAN PL61109010140000071219812874, contact jan@wp.pl", encoding="utf-8")

# Polish test data (names, numbers, places) is intentional: several tools target Polish registries and formats.
CASES = [
    ("multisearch", {"query": "Jan Kowalski"}), ("permutator", {"first_name": "Anna", "last_name": "Żółć"}),
    ("translit", {"text": "Щербаков Дмитрий"}), ("phonescope", {"number": "+48 601 234 567"}),
    ("mailscope", {"email": "kontakt@gov.pl"}), ("stamp", {"file": str(eml)}), ("bazar", {"query": "rower"}),
    ("linkscope", {"url": "http://github.com"}), ("timelab", {"url": "uw.edu.pl"}), ("safecheck", {"domain": "pkobp.pl", "limit": "120"}),
    ("patternlab", {"file": str(txt)}), ("myip", {}), ("traceroute", {"host": "wp.pl", "max_hops": "20"}),
    ("registrypl", {"nip": "7740001454"}), ("corpscope", {"name": "PKN ORLEN"}), ("chainlab", {"address": "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"}),
    ("geoconvert", {"coords": "54°26'29.76\"N 18°33'36.36\"E"}), ("geoquery", {"coords": "54.4416,18.5601", "tags": "amenity=pharmacy", "radius": "800"}),
    ("gnomon", {"coords": "52.2297,21.0122", "time": "2026-12-21T12:00:00+01:00"}), ("eter", {"mcc": "260", "mnc": "2", "lac": "58140", "cid": "10351"}),
    ("radar", {"coords": "52.17,20.97", "radius_km": "60"}), ("spectrum", {"frequency": "446.00625 MHz"}),
    ("guardian", {"coords": "52.2297,21.0122", "radius": "1500"}), ("raylab", {"points": "52.20,20.90@60;52.20,21.10@300;52.30,21.00@180"}),
    ("filelab", {"file": str(jpg)}), ("lenslab", {"url": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Example.jpg"}),
    ("factlab", {"query": "5G coronavirus"}), ("ipscope", {"target": "wp.pl"}), ("report", {}),
]


def akita(*args: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "akita.cli", *args], cwd=ENGINE, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def main() -> int:
    r = akita("case", "new", f"E2E {time.strftime('%Y%m%d-%H%M%S')}")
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
            res = Path(j["out"]) / ("report.json" if tool == "ipscope" else "result.json")
            w = json.loads(res.read_text(encoding="utf-8")) if res.is_file() else {}
            rows = len(w.get("results") or w.get("wyniki") or w.get("findings") or [])
            rels = len(w.get("relations") or [])
            scal = [f"{k}={v}" for k, v in w.items() if isinstance(v, (str, int, float)) and k not in ("results", "wyniki", "findings")][:2]
            note = "; ".join(scal)[:110]
        except Exception as e:
            note = f"{e} {p.stderr[-200:]}"
        ok = status == "done" and (rows > 0 or tool == "report")
        fails += not ok
        out.append({"tool": tool, "status": status, "rows": rows, "relations": rels, "s": round(dt, 1), "ok": ok, "notes": note})
        print(f"{'OK  ' if ok else 'FAIL'} {tool:12} {status:8} rows={rows:<4} relations={rels:<4} {dt:5.1f}s  {note}", flush=True)
    from akita.core import Engine
    from akita.host import dispatch
    eng = Engine()
    g = dispatch(eng, "case.graph", {})
    v = dispatch(eng, "log.verify", {})
    ev = dispatch(eng, "evidence.verify", {})
    eng.close()
    print(f"\ncase.graph: {len(g['nodes'])} nodes, {len(g['edges'])} edges; log.verify ok={v.get('ok')}; evidence.verify ok={ev.get('ok')}")
    (ROOT / "e2e_result.json").write_text(json.dumps({"tools": out, "graph": {"nodes": len(g["nodes"]), "edges": len(g["edges"])},
                                                      "log_ok": v.get("ok"), "evidence_ok": ev.get("ok")}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResult: {len(CASES) - fails}/{len(CASES)} tools OK")
    return 1 if fails or not v.get("ok") or not ev.get("ok") else 0


if __name__ == "__main__":
    sys.exit(main())
