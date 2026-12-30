"""Report section: the investigation by Berkeley Protocol phases (OHCHR/UC Berkeley 2022)."""
from __future__ import annotations

import json


def process_section(case: str, log: list, ev: list) -> list[str]:
    from ..board import INFO_GRADES, LEGACY, SOURCE_GRADES, STAGES, migrate_board
    from ..core import Paths
    f = Paths.resolve().home / "board" / f"{case}.json"
    if not f.exists():
        return []
    d = migrate_board(json.loads(f.read_text(encoding="utf-8")))
    md = ["## Investigation process (Berkeley Protocol)", "",
          "Phases: plan → reconnaissance → triage → collection → preservation → verification → analysis → report.", ""]
    cnt: dict[str, int] = {}
    for entry in log:
        try:
            p = json.loads(entry.get("params") or "{}")
        except ValueError:
            p = {}
        st = p.get("stage") or p.get("etap")
        st = LEGACY.get(st, st)
        if st:
            cnt[st] = cnt.get(st, 0) + 1
    md += ["| phase | logged actions |", "|---|---|"] + [f"| {n} | {cnt.get(s, 0)} |" for s, n in STAGES] + [""]
    pl = d.get("plan") or {}
    md += ["### Plan", ""] + [f"{i}. {q}" for i, q in enumerate(pl.get("questions") or [], 1)]
    md += ["", f"- Scope: {pl.get('scope') or '—'}", f"- Legal and ethical limits: {pl.get('limits') or '—'}", ""]
    if pl.get("hypotheses"):
        md += ["| hypothesis | status |", "|---|---|"] + [f"| {h['text']} | {h['status']} |" for h in pl["hypotheses"]] + [""]
    tri = [x for x in d.get("triage") or [] if x.get("status") != "pending"]
    if tri:
        md += ["### Triage", "", "| item | decision | justification |", "|---|---|---|"]
        md += [f"| {x['label'].replace('|', '/')} | {x['status']} | {x['reason'].replace('|', '/')} |" for x in tri] + [""]
    names = {e["sha256"]: e.get("original_name", "") for e in ev}
    ver = d.get("verify") or {}
    md += ["### Evidence verification", "", "| evidence | source | information | verdict |", "|---|---|---|---|"]
    for sha, name in names.items():
        c = ver.get(sha) or {}
        src = f"{c['source']} ({SOURCE_GRADES[c['source']]})" if c.get("source") else "—"
        inf = f"{c['info']} ({INFO_GRADES[c['info']]})" if c.get("info") else "—"
        md.append(f"| `{sha[:16]}…` {name} | {src} | {inf} | {c.get('verdict', 'no card')} |")
    md.append("")
    return md
