"""Case report (Markdown + HTML) and the relation graph built from the `relations` field of tool results."""
from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path

RESULT_FILES = ("result.json", "report.json", "wynik.json", "raport.json")  # current names first, then pre-0.1-alpha.1


def rel_get(rel: dict, key: str) -> str:
    """Read a relation field; accepts current English keys and legacy Polish ones."""
    legacy = {"from": "od", "to": "do", "relation": "relacja", "source": "źródło"}[key]
    return str(rel.get(key) or rel.get(legacy) or "").strip()


def rows_of(res: dict) -> list:
    return res.get("results") or res.get("wyniki") or res.get("findings") or []


def _runs(case: str) -> list[dict]:
    from ..runner import home
    base = home() / "runs" / case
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
        w = next((d / n for n in RESULT_FILES if (d / n).is_file()), None)
        if w:
            try:
                res = json.loads(w.read_text(encoding="utf-8"))
            except Exception:
                res = {}
        out.append({"dir": d, "manifest": m, "result": res if isinstance(res, dict) else {}})
    return out


def case_graph(case: str) -> dict:
    nodes, edges = {}, {}
    for r in _runs(case):
        for rel in r["result"].get("relations") or []:
            a, b = rel_get(rel, "from"), rel_get(rel, "to")
            if not a or not b or a == b:
                continue
            for n in (a, b):
                nodes.setdefault(n, {"id": n, "degree": 0})
            k = (a, rel_get(rel, "relation"), b)
            if k not in edges:
                edges[k] = {"from": a, "relation": rel_get(rel, "relation"), "to": b,
                            "source": rel_get(rel, "source") or r["manifest"].get("tool")}
                nodes[a]["degree"] += 1; nodes[b]["degree"] += 1
    return {"nodes": sorted(nodes.values(), key=lambda n: -n["degree"])[:400], "edges": list(edges.values())[:1500]}


def report(case: str = "") -> dict:
    from ..core import Engine
    from ..tsa import list_stamps
    eng = Engine()
    try:
        case = case or eng.current_case()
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
    md = [f"# Case report: {info.get('title', case)}", "", f"- Identifier: `{case}`", f"- Generated: {now}",
          f"- Log integrity: {'OK' if chain.get('ok') else 'BROKEN'} ({chain.get('entries', chain.get('count', '?'))} entries)",
          f"- Evidence: {len(ev)} · tool runs: {len(runs)} · notes: {len(notes)} · RFC 3161 timestamps: {len(stamps)}", ""]
    from .process_report import process_section
    md += process_section(case, log, ev)
    md += ["## Tool runs", "", "| time | tool | parameters | result | rows |", "|---|---|---|---|---|"]
    for r in runs:
        m, w = r["manifest"], r["result"]
        par = ", ".join(f"{k}={v}" for k, v in (m.get("params") or {}).items())[:120]
        md.append(f"| {r['dir'].name} | {m.get('tool')} | {par.replace('|', '/')} | {'OK' if m.get('exit') == 0 else 'error ' + str(m.get('exit'))} | {len(rows_of(w))} |")
    md += ["", "## Key findings", ""]
    for r in runs:
        w = r["result"]
        sc = {k: v for k, v in w.items() if isinstance(v, (str, int, float)) and k not in ("results", "wyniki", "findings")}
        if sc:
            md.append(f"### {r['manifest'].get('tool')} ({r['dir'].name})")
            md += [f"- **{k}**: {str(v)[:300]}" for k, v in list(sc.items())[:12]]
            md.append("")
    if graph["edges"]:
        md += ["## Relations", "", "| from | relation | to | source |", "|---|---|---|---|"]
        md += [f"| {e['from']} | {e['relation']} | {e['to']} | {e['source']} |" for e in graph["edges"][:300]]
        md.append("")
    md += ["## Evidence", "", "| SHA-256 | file | source | added |", "|---|---|---|---|"]
    for e in ev:
        md.append(f"| `{str(e.get('sha256', ''))[:16]}…` | {e.get('original_name') or e.get('name') or e.get('path', '')} | {e.get('source', '') or ''} | {e.get('added') or e.get('ts', '')} |")
    md += ["", "## RFC 3161 timestamps", ""]
    md += [f"- {s.get('label', '')}: `{str(s.get('digest', s.get('sha256', '')))[:16]}…` — {s.get('gen_time', s.get('ts', ''))} ({s.get('tsa', '')})" for s in stamps] or ["- none"]
    md += ["", "## Activity log (last 200)", "", "| no. | time | action | tool |", "|---|---|---|---|"]
    for l in log[-200:]:
        md.append(f"| {l.get('seq')} | {l.get('ts')} | {l.get('action')} | {l.get('tool') or ''} |")
    md += ["", "---", "Report generated by AKITA — Advanced Kit for Intelligence & Threat Analysis. SHA-256 checksums let you verify the evidence with `akita evidence verify`."]
    text = "\n".join(md)
    out = Path(os.environ.get("AKITA_RUN_DIR") or ".")
    (out / "report.md").write_text(text, encoding="utf-8")
    (out / "report.html").write_text(_html(text, info.get("title", case)), encoding="utf-8")
    return {"case": case, "runs": len(runs), "evidence": len(ev), "relations count": len(graph["edges"]),
            "log": "OK" if chain.get("ok") else "BROKEN", "files": "report.md, report.html",
            "results": [{"section": l} for l in md if l.startswith("## ")], "relations": []}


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
    return f"<!doctype html><html lang=en><meta charset=utf-8><title>{html.escape(title)}</title><style>{css}</style><body>{''.join(out)}</body></html>"
