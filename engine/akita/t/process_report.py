"""Sekcja raportu: przebieg dochodzenia według faz Protokołu z Berkeley (OHCHR/UC Berkeley 2022)."""
from __future__ import annotations

import json


def process_section(case: str, log: list, ev: list) -> list[str]:
    from ..board import INFO_GRADES, SOURCE_GRADES, STAGES
    from ..core import Paths
    f = Paths.resolve().home / "tablica" / f"{case}.json"
    if not f.exists():
        return []
    d = json.loads(f.read_text(encoding="utf-8"))
    md = ["## Przebieg dochodzenia (Protokół z Berkeley)", "",
          "Fazy: plan → rozpoznanie → ocena wstępna → zbieranie → zabezpieczenie → weryfikacja → analiza → raport.", ""]
    cnt: dict[str, int] = {}
    for entry in log:
        try:
            st = json.loads(entry.get("params") or "{}").get("etap")
        except ValueError:
            st = None
        if st:
            cnt[st] = cnt.get(st, 0) + 1
    md += ["| faza | czynności w dzienniku |", "|---|---|"] + [f"| {n} | {cnt.get(s, 0)} |" for s, n in STAGES] + [""]
    pl = d.get("plan") or {}
    md += ["### Plan", ""] + [f"{i}. {q}" for i, q in enumerate(pl.get("pytania") or [], 1)]
    md += ["", f"- Zakres: {pl.get('zakres') or '—'}", f"- Ograniczenia prawne i etyczne: {pl.get('ograniczenia') or '—'}", ""]
    if pl.get("hipotezy"):
        md += ["| hipoteza | status |", "|---|---|"] + [f"| {h['tekst']} | {h['status']} |" for h in pl["hipotezy"]] + [""]
    tri = [x for x in d.get("triage") or [] if x.get("status") != "do oceny"]
    if tri:
        md += ["### Ocena wstępna", "", "| znalezisko | decyzja | uzasadnienie |", "|---|---|---|"]
        md += [f"| {x['label'].replace('|', '/')} | {x['status']} | {x['reason'].replace('|', '/')} |" for x in tri] + [""]
    names = {e["sha256"]: e.get("original_name", "") for e in ev}
    ver = d.get("verify") or {}
    md += ["### Weryfikacja dowodów", "", "| dowód | źródło | informacja | werdykt |", "|---|---|---|---|"]
    for sha, name in names.items():
        c = ver.get(sha) or {}
        src = f"{c['source']} ({SOURCE_GRADES[c['source']]})" if c.get("source") else "—"
        inf = f"{c['info']} ({INFO_GRADES[c['info']]})" if c.get("info") else "—"
        md.append(f"| `{sha[:16]}…` {name} | {src} | {inf} | {c.get('verdict', 'brak karty')} |")
    md.append("")
    return md
