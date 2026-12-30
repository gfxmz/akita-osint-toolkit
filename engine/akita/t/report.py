"""Raport sprawy (Markdown + HTML) i graf powiązań zbudowany z pól `relations` wyników narzędzi."""
from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def _runs(case: str) -> list[dict]:
    from ..runner import home
    base = home() / "przebiegi" / case
    out = []
    if not base.is_dir():
        return out
    for d in sorted(base.iterdir()):
        mf = d / "_manifest.json"
        if not mf.is_file():
            continue
        try:
            m = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            continue
        res = {}
        w = next((d / n for n in ("wynik.json", "raport.json") if (d / n).is_file()), d / "wynik.json")
        if w.is_file():
            try:
                res = json.loads(w.read_text(encoding="utf-8"))
            except Exception:
                res = {}
        out.append({"dir": d, "manifest": m, "wynik": res if isinstance(res, dict) else {}})
    return out


def case_graph(case: str) -> dict:
    nodes, edges = {}, {}
    for r in _runs(case):
        for rel in r["wynik"].get("relations") or []:
            a, b = str(rel.get("od") or "").strip(), str(rel.get("do") or "").strip()
            if not a or not b or a == b:
                continue
            for n in (a, b):
                nodes.setdefault(n, {"id": n, "stopień": 0})
            k = (a, rel.get("relacja", ""), b)
            if k not in edges:
                edges[k] = {"od": a, "relacja": rel.get("relacja", ""), "do": b, "źródło": rel.get("źródło") or r["manifest"].get("tool")}
                nodes[a]["stopień"] += 1; nodes[b]["stopień"] += 1
    return {"nodes": sorted(nodes.values(), key=lambda n: -n["stopień"])[:400], "edges": list(edges.values())[:1500]}


def report(sprawa: str = "") -> dict:
    from ..core import Engine
    from ..tsa import list_stamps
    eng = Engine()
    try:
        case = sprawa or eng.current_case()
        info = eng.get_case(case) or {"slug": case}
        ev = eng.list_evidence(case)
        log = eng.log_entries(case)
        notes = eng.list_notes(case)
        try:
            stamps = list_stamps(eng, case)
        except Exception:
            stamps = []
        chain = eng.log_verify()
    finally:
        eng.close()
    runs = _runs(case)
    graph = case_graph(case)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    md = [f"# Raport sprawy: {info.get('title', case)}", "", f"- Identyfikator: `{case}`", f"- Wygenerowano: {now}",
          f"- Integralność dziennika: {'OK' if chain.get('ok') else 'NARUSZONA'} ({chain.get('entries', chain.get('count', '?'))} wpisów)",
          f"- Dowodów: {len(ev)} · przebiegów narzędzi: {len(runs)} · notatek: {len(notes)} · znaczników czasu RFC 3161: {len(stamps)}", ""]
    from .process_report import process_section
    md += process_section(case, log, ev)
    md += ["## Przebiegi narzędzi", "", "| czas | narzędzie | parametry | wynik | trafień |", "|---|---|---|---|---|"]
    for r in runs:
        m, w = r["manifest"], r["wynik"]
        rows = w.get("wyniki") or w.get("findings") or []
        par = ", ".join(f"{k}={v}" for k, v in (m.get("params") or {}).items())[:120]
        md.append(f"| {r['dir'].name} | {m.get('tool')} | {par.replace('|', '/')} | {'OK' if m.get('exit') == 0 else 'błąd ' + str(m.get('exit'))} | {len(rows)} |")
    md += ["", "## Najważniejsze ustalenia", ""]
    for r in runs:
        w = r["wynik"]
        sc = {k: v for k, v in w.items() if isinstance(v, (str, int, float)) and k not in ("wyniki", "findings")}
        if sc:
            md.append(f"### {r['manifest'].get('tool')} ({r['dir'].name})")
            md += [f"- **{k}**: {str(v)[:300]}" for k, v in list(sc.items())[:12]]
            md.append("")
    if graph["edges"]:
        md += ["## Powiązania", "", "| od | relacja | do | źródło |", "|---|---|---|---|"]
        md += [f"| {e['od']} | {e['relacja']} | {e['do']} | {e['źródło']} |" for e in graph["edges"][:300]]
        md.append("")
    md += ["## Dowody", "", "| SHA-256 | plik | źródło | dodano |", "|---|---|---|---|"]
    for e in ev:
        md.append(f"| `{str(e.get('sha256', ''))[:16]}…` | {e.get('name') or e.get('path', '')} | {e.get('source', '')} | {e.get('added') or e.get('ts', '')} |")
    md += ["", "## Znaczniki czasu RFC 3161", ""]
    md += [f"- {s.get('label', '')}: `{str(s.get('digest', s.get('sha256', '')))[:16]}…` — {s.get('gen_time', s.get('ts', ''))} ({s.get('tsa', '')})" for s in stamps] or ["- brak"]
    md += ["", "## Dziennik czynności (ostatnie 200)", "", "| nr | czas | czynność | narzędzie |", "|---|---|---|---|"]
    for l in log[-200:]:
        md.append(f"| {l.get('seq')} | {l.get('ts')} | {l.get('action')} | {l.get('tool') or ''} |")
    md += ["", "---", "Raport wygenerowany przez AKITA — Advanced Kit for Intelligence & Threat Analysis. Sumy SHA-256 pozwalają zweryfikować dowody poleceniem `akita evidence verify`."]
    text = "\n".join(md)
    out = Path(os.environ.get("AKITA_RUN_DIR") or ".")
    (out / "raport.md").write_text(text, encoding="utf-8")
    (out / "raport.html").write_text(_html(text, info.get("title", case)), encoding="utf-8")
    return {"sprawa": case, "przebiegów": len(runs), "dowodów": len(ev), "powiązań": len(graph["edges"]),
            "dziennik": "OK" if chain.get("ok") else "NARUSZONY", "pliki": "raport.md, raport.html",
            "wyniki": [{"sekcja": l} for l in md if l.startswith("## ")], "relations": []}


def _html(md: str, title: str) -> str:
    out, in_table = [], False
    for line in md.splitlines():
        if line.startswith("|"):
            cells = [html.escape(c.strip()) for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_table:
                out.append("<table>"); in_table = True
                out.append("<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>"); continue
            out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"); continue
        if in_table:
            out.append("</table>"); in_table = False
        e = html.escape(line).replace("`", "")
        if line.startswith("### "): out.append(f"<h3>{e[4:]}</h3>")
        elif line.startswith("## "): out.append(f"<h2>{e[3:]}</h2>")
        elif line.startswith("# "): out.append(f"<h1>{e[2:]}</h1>")
        elif line.startswith("- "): out.append(f"<p>• {e[2:].replace('**', '')}</p>")
        elif line == "---": out.append("<hr>")
        elif line: out.append(f"<p>{e}</p>")
    if in_table:
        out.append("</table>")
    css = ("body{font:14px/1.5 Arial,sans-serif;color:#1a1a1a;background:#fff;max-width:1100px;margin:2em auto;padding:0 1em}"
           "h1,h2,h3{color:#111}h2{border-bottom:1px solid #999;padding-bottom:.2em}table{border-collapse:collapse;width:100%;font-size:12px}"
           "th,td{border:1px solid #bbb;padding:3px 6px;text-align:left;vertical-align:top;word-break:break-word}th{background:#e6e6e6}")
    return f"<!doctype html><html lang=pl><meta charset=utf-8><title>{html.escape(title)}</title><style>{css}</style><body>{''.join(out)}</body></html>"
