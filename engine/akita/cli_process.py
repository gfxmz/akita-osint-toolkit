"""Polecenia CLI procesu dochodzenia: status, tablica, zadania, plan, ocena wstępna, weryfikacja,
podpowiedzi narzędzi, graf, raport, źródła. Odpowiedniki metod hosta HUB (patrz PARITY)."""
from __future__ import annotations

import json
from pathlib import Path

from .board import COLUMNS, INFO_GRADES, PIN_KINDS, SOURCE_GRADES, STAGES, Board, suggest
from .core import AkitaError, Engine

# Metoda hosta (HUB) -> polecenie CLI. Test zgodności pilnuje, by każda metoda miała odpowiednik.
PARITY = {
    "ping": "akita --version",
    "case.list": "akita case list", "case.new": "akita case new", "case.use": "akita case use",
    "case.show": "akita case show", "case.graph": "akita graph",
    "evidence.list": "akita evidence list", "evidence.verify": "akita evidence verify", "evidence.add": "akita evidence add",
    "log.list": "akita log list", "log.verify": "akita log verify", "log.add": "akita note add",
    "note.list": "akita note list", "note.read": "akita note show", "note.write": "akita note edit",
    "note.new": "akita note new", "note.journal": "akita note add",
    "tool.list": "akita tool list", "tool.run": "akita tool run", "tool.start": "akita tool start",
    "tool.status": "akita tool status", "tool.jobs": "akita tool jobs", "tool.result": "akita tool result",
    "tool.cancel": "akita tool cancel", "tool.install": "akita tool install",
    "stamp.log": "akita stamp log", "stamp.list": "akita stamp list", "stamp.verify": "akita stamp verify",
    "secret.list": "akita secret list", "secret.set": "akita secret set", "secret.delete": "akita secret delete",
    "cli.exec": "akita shell",
    "board.get": "akita board", "board.status": "akita status",
    "task.add": "akita task add", "task.update": "akita task move", "task.delete": "akita task rm", "task.run": "akita task run",
    "pin.add": "akita pin add", "pin.delete": "akita pin rm",
    "plan.set": "akita plan set", "plan.hypothesis": "akita plan status",
    "triage.add": "akita triage add", "triage.decide": "akita triage collect",
    "verify.set": "akita verify set",
    "suggest": "akita suggest", "sources": "akita sources", "report.build": "akita report",
}

BAR = "─"


def _params(items: list[str]) -> dict:
    out = {}
    for it in items:
        if "=" not in it:
            raise AkitaError(f"Parametr w formacie NAZWA=WARTOŚĆ: {it!r}")
        k, v = it.split("=", 1)
        out[k.strip()] = v
    return out


def add_parsers(s) -> None:
    s.add_parser("status", help="stan sprawy w procesie dochodzenia (odpowiednik Tablicy)")
    s.add_parser("board", help="tablica: zadania w kolumnach i przypięte elementy")
    s.add_parser("tui", help="pełnoekranowy interfejs tekstowy")

    t = s.add_parser("task", help="zadania na tablicy").add_subparsers(dest="cmd", required=True)
    ta = t.add_parser("add")
    ta.add_argument("title")
    ta.add_argument("--stage", default="rozpoznanie", help="etap 0–7 lub nazwa (plan, rozpoznanie, …)")
    ta.add_argument("--tool", help="narzędzie do uruchomienia z zadania")
    ta.add_argument("-p", "--param", action="append", default=[], metavar="NAZWA=WARTOŚĆ")
    ta.add_argument("--note", default="")
    t.add_parser("list")
    tm = t.add_parser("move")
    tm.add_argument("id")
    tm.add_argument("column", choices=list(COLUMNS))
    tst = t.add_parser("stage")
    tst.add_argument("id")
    tst.add_argument("stage")
    td = t.add_parser("done")
    td.add_argument("id")
    td.add_argument("--result", default="")
    tr = t.add_parser("run")
    tr.add_argument("id")
    tr.add_argument("--route", choices=["direct", "proxy", "tor", "none"])
    t.add_parser("rm").add_argument("id")

    p = s.add_parser("pin", help="przypięte elementy tablicy").add_subparsers(dest="cmd", required=True)
    pa = p.add_parser("add")
    pa.add_argument("kind", choices=PIN_KINDS)
    pa.add_argument("label")
    pa.add_argument("--ref", default="", help="adres, SHA-256 dowodu, plik notatki, współrzędne…")
    p.add_parser("list")
    p.add_parser("rm").add_argument("id")

    pl = s.add_parser("plan", help="etap 0: pytania badawcze, zakres, hipotezy").add_subparsers(dest="cmd", required=True)
    pl.add_parser("show")
    ps = pl.add_parser("set")
    ps.add_argument("--pytanie", action="append", help="pytanie badawcze (można wiele; zastępuje listę)")
    ps.add_argument("--zakres")
    ps.add_argument("--ograniczenia", help="ograniczenia prawne i etyczne")
    pl.add_parser("hipoteza").add_argument("text")
    ph = pl.add_parser("status", help="status hipotezy")
    ph.add_argument("id")
    ph.add_argument("status", choices=["otwarta", "potwierdzona", "obalona"])

    tg = s.add_parser("triage", help="etap 2: ocena wstępna – zbierać czy nie").add_subparsers(dest="cmd", required=True)
    tga = tg.add_parser("add")
    tga.add_argument("ref", help="adres lub opis znaleziska")
    tga.add_argument("--label", default="")
    tga.add_argument("--source", default="")
    tg.add_parser("list")
    for name in ("collect", "reject"):
        x = tg.add_parser(name)
        x.add_argument("id")
        x.add_argument("reason", help="uzasadnienie (istotność, proporcjonalność, prywatność)")

    v = s.add_parser("verify", help="etap 5: karta weryfikacji dowodu").add_subparsers(dest="cmd", required=True)
    v.add_parser("list")
    vs = v.add_parser("set")
    vs.add_argument("sha", help="SHA-256 dowodu (min. 6 znaków)")
    vs.add_argument("--source", choices=list(SOURCE_GRADES) + [x.lower() for x in SOURCE_GRADES], help="wiarygodność źródła A–F")
    vs.add_argument("--info", choices=list(INFO_GRADES), help="wiarygodność informacji 1–6")
    vs.add_argument("--file", help="analiza pliku (metadane, ślady edycji)")
    vs.add_argument("--content", help="analiza treści (miejsce, czas, spójność)")
    vs.add_argument("--verdict", choices=["w toku", "zweryfikowany", "odrzucony"])
    vs.add_argument("--note")

    sg = s.add_parser("suggest", help="rozpoznaje typ tropu i podpowiada narzędzia")
    sg.add_argument("value")
    sg.add_argument("--run", type=int, metavar="N", help="uruchom N-tą podpowiedź w tle (od 1)")
    sg.add_argument("--task", action="store_true", help="dodaj podpowiedzi jako zadania na tablicy")

    gr = s.add_parser("graph", help="etap 6: graf powiązań sprawy")
    gr.add_argument("--format", choices=["tree", "graphml", "dot", "json"], default="tree")
    gr.add_argument("-o", "--output", help="plik wynikowy (domyślnie ekran)")

    s.add_parser("report", help="etap 7: raport sprawy (MD + HTML)")

    so = s.add_parser("sources", help="katalog serwisów OSINT i repozytoriów open source")
    so.add_argument("query", nargs="?", default="")
    so.add_argument("--repos", action="store_true", help="repozytoria zamiast serwisów")
    so.add_argument("-n", type=int, default=40)


def _stage_line(st: dict) -> str:
    cells = []
    for i, s in enumerate(st["stages"]):
        mark = "▶" if s["id"] == st["stage"] else " "
        cells.append(f"{mark}{i} {s['name']} [{s['n']}]")
    return "  ".join(cells)


def print_status(st: dict) -> None:
    print(f"Sprawa: {st['title']} ({st['case']})")
    print(BAR * 78)
    print(_stage_line(st))
    print(BAR * 78)
    c = st["columns"]
    print(f"Zadania: do zrobienia {c['todo']} · w toku {c['doing']} · ustalone {c['done']} · przypięte {st['pins']}")
    for j in st["jobs"]:
        print(f"  ⟳ {j.get('tool')} {j.get('id')} ({j.get('status')})")
    for w in st["warnings"]:
        print(f"  ! {w}")
    if st["log"]:
        print("Ostatnie zdarzenia:")
        for e in st["log"][-5:]:
            print(f"  {e['ts'][11:19]}  {e['action']}")


def print_board(d: dict) -> None:
    names = {s: n for s, n in STAGES}
    cols = {c: [t for t in d["tasks"] if t["column"] == c] for c in COLUMNS}
    for c, label in COLUMNS.items():
        print(f"■ {label} ({len(cols[c])})")
        for t in cols[c]:
            extra = f"  [{t['tool']}]" if t.get("tool") else ""
            res = f"  → {t['result']}" if t.get("result") else ""
            print(f"   {t['id']}  {names[t['stage']]:<14} {t['title']}{extra}{res}")
    print(f"■ Przypięte ({len(d['pins'])})")
    for p in d["pins"]:
        print(f"   {p['id']}  {p['kind']:<8} {p['label']}  {p['ref']}")


def graph_export(g: dict, fmt: str) -> str:
    from xml.sax.saxutils import quoteattr
    if fmt == "json":
        return json.dumps(g, ensure_ascii=False, indent=2)
    if fmt == "dot":
        q = lambda s: '"' + str(s).replace('"', '\\"') + '"'  # noqa: E731
        lines = ["digraph akita {", "  node [shape=box, color=gray30, fontname=Arial];"]
        lines += [f"  {q(e['od'])} -> {q(e['do'])} [label={q(e['relacja'])}];" for e in g["edges"]]
        return "\n".join(lines + ["}"]) + "\n"
    if fmt == "graphml":
        idx = {n["id"]: f"n{i}" for i, n in enumerate(g["nodes"])}
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
               '<key id="label" for="node" attr.name="label" attr.type="string"/>',
               '<key id="rel" for="edge" attr.name="relacja" attr.type="string"/>',
               '<graph edgedefault="directed">']
        out += [f'<node id="{idx[n["id"]]}"><data key="label">{quoteattr(n["id"])[1:-1]}</data></node>' for n in g["nodes"]]
        out += [f'<edge source="{idx[e["od"]]}" target="{idx[e["do"]]}"><data key="rel">{quoteattr(e["relacja"])[1:-1]}</data></edge>'
                for e in g["edges"] if e["od"] in idx and e["do"] in idx]
        return "\n".join(out + ["</graph>", "</graphml>"]) + "\n"
    # drzewo: węzły od najwyższego stopnia, z relacjami wychodzącymi
    by = {}
    for e in g["edges"]:
        by.setdefault(e["od"], []).append(e)
    lines = []
    for n in g["nodes"][:60]:
        if n["id"] not in by:
            continue
        lines.append(f"{n['id']}  (stopień {n['stopień']})")
        es = by[n["id"]]
        for i, e in enumerate(es[:25]):
            lines.append(f"  {'└' if i == len(es[:25]) - 1 else '├'}─{e['relacja']}→ {e['do']}")
    return "\n".join(lines) if lines else "(brak powiązań – uruchom narzędzia, które zwracają relacje)"


def data_file(name: str) -> Path:
    return Path(__file__).parent / "data" / name


def sources(query: str = "", repos: bool = False, limit: int = 40) -> list[dict]:
    q = query.lower().strip()
    rows = []
    if repos:
        for g in json.loads(data_file("repos.json").read_text(encoding="utf-8")):
            for name, url, d, lic, stars, inp, integ in g["items"]:
                if not q or q in f"{name} {url} {d} {lic} {inp} {g['t']}".lower():
                    rows.append({"kategoria": g["t"], "nazwa": name, "licencja": lic, "gwiazdki": stars,
                                 "wejście": inp, "w_akita": integ, "adres": url, "opis": d})
    else:
        for g in json.loads(data_file("external.json").read_text(encoding="utf-8")):
            for name, url, d in g["items"]:
                if not q or q in f"{name} {url} {d} {g['t']}".lower():
                    rows.append({"grupa": g["t"], "nazwa": name, "adres": url, "opis": d})
    return rows[:limit] if limit else rows


def build_report(eng: Engine, case: str) -> dict:
    from . import runner
    return runner.run_tool(eng, "report", {}, case=case)


def run_process(args, eng: Engine, out, table) -> int | None:
    """Zwraca kod wyjścia albo None, jeśli polecenie nie należy do tego modułu."""
    j = args.json
    g, cmd = args.group, getattr(args, "cmd", None)
    if g == "status":
        out(Board(eng).status(), j, print_status)
    elif g == "board":
        out(Board(eng).full(), j, print_board)
    elif g == "tui":
        from .tui import run_tui
        return run_tui()
    elif g == "task":
        b = Board(eng)
        if cmd == "add":
            r = b.task_add(args.title, args.stage, args.tool, _params(args.param), note=args.note)
            out(r, j, lambda d: print(f"Dodano zadanie {d['id']}: {d['title']}"))
        elif cmd == "list":
            out(b.full()["tasks"], j, lambda d: table(d, ["id", "column", "stage", "title", "tool", "result"]))
        elif cmd == "move":
            out(b.task_update(args.id, column=args.column), j, lambda d: print(f"{d['id']} → {COLUMNS[d['column']]}"))
        elif cmd == "stage":
            out(b.task_update(args.id, stage=args.stage), j, lambda d: print(f"{d['id']} → etap {d['stage']}"))
        elif cmd == "done":
            out(b.task_update(args.id, column="done", result=args.result or None), j, lambda d: print(f"{d['id']} → Ustalone"))
        elif cmd == "run":
            out(b.task_run(args.id, args.route), j, lambda d: print(f"{d['id']} → W toku, przebieg {d['job']}"))
        elif cmd == "rm":
            out(b.task_delete(args.id), j, lambda d: print(f"Usunięto {d['deleted']}"))
    elif g == "pin":
        b = Board(eng)
        if cmd == "add":
            out(b.pin_add(args.kind, args.label, args.ref), j, lambda d: print(f"Przypięto {d['id']}"))
        elif cmd == "list":
            out(b.load()["pins"], j, lambda d: table(d, ["id", "kind", "label", "ref"]))
        elif cmd == "rm":
            out(b.pin_delete(args.id), j, lambda d: print(f"Odpięto {d['deleted']}"))
    elif g == "plan":
        b = Board(eng)
        def show(pl):
            print("Pytania badawcze:")
            for i, q in enumerate(pl["pytania"], 1):
                print(f"  {i}. {q}")
            print(f"Zakres: {pl['zakres'] or '—'}\nOgraniczenia: {pl['ograniczenia'] or '—'}\nHipotezy:")
            for h in pl["hipotezy"]:
                print(f"  {h['id']}  [{h['status']}] {h['tekst']}")
        if cmd == "show":
            out(b.load()["plan"], j, show)
        elif cmd == "set":
            out(b.plan_set(args.pytanie, args.zakres, args.ograniczenia), j, show)
        elif cmd == "hipoteza":
            out(b.plan_set(hipoteza=args.text), j, show)
        elif cmd == "status":
            out(b.hypothesis_set(args.id, args.status), j, lambda d: print(f"{d['id']} → {d['status']}"))
    elif g == "triage":
        b = Board(eng)
        if cmd == "add":
            out(b.triage_add(args.ref, args.label, args.source), j, lambda d: print(f"Do oceny: {d['id']} {d['label']}"))
        elif cmd == "list":
            out(b.load()["triage"], j, lambda d: table(d, ["id", "status", "label", "ref", "reason"]))
        else:
            r = b.triage_decide(args.id, "zbierz" if cmd == "collect" else "odrzuć", args.reason)
            out(r, j, lambda d: print(f"{d['id']} → {d['status']}" + (" (dodano zadanie zabezpieczenia)" if d["status"] == "zbierz" else "")))
    elif g == "verify":
        b = Board(eng)
        if cmd == "list":
            d = b.load()["verify"]
            ev = eng.list_evidence(b.case)
            rows = [{"sha256": e["sha256"][:16], "plik": e.get("original_name", ""),
                     "ocena": (d.get(e["sha256"], {}).get("source", "") + d.get(e["sha256"], {}).get("info", "")) or "—",
                     "werdykt": d.get(e["sha256"], {}).get("verdict", "brak karty")} for e in ev]
            out(rows, j, lambda r: table(r, ["sha256", "ocena", "werdykt", "plik"]))
        else:
            r = b.verify_set(args.sha, args.source, args.info, args.file, args.content, args.verdict, args.note)
            out(r, j, lambda d: print(f"{d['sha256'][:16]}…  ocena {d['source'] or '?'}{d['info'] or '?'}  werdykt: {d['verdict']}"))
    elif g == "suggest":
        r = suggest(args.value)
        if args.task or args.run:
            b = Board(eng)
            if args.task:
                r["tasks"] = [b.task_add(f"{t['title']}: {r['value']}", "rozpoznanie", t["tool"], t["input"]) for t in r["tools"]]
            if args.run:
                if not 1 <= args.run <= len(r["tools"]):
                    raise AkitaError(f"Podaj numer 1–{len(r['tools'])}")
                t = r["tools"][args.run - 1]
                task = b.task_add(f"{t['title']}: {r['value']}", "rozpoznanie", t["tool"], t["input"])
                r["started"] = b.task_run(task["id"])
        def show(d):
            print(f"Typ: {', '.join(d['types']) or 'nierozpoznany'}")
            for i, t in enumerate(d["tools"], 1):
                print(f"  {i:>2}. {t['tool']:<14} {t['title']}{'' if t['available'] else '  (wymaga instalacji)'}")
            if d.get("started"):
                print(f"Uruchomiono: przebieg {d['started']['job']} (zadanie {d['started']['id']})")
            if d.get("tasks"):
                print(f"Dodano {len(d['tasks'])} zadań na tablicę.")
        out(r, j, show)
    elif g == "graph":
        from .t.report import case_graph
        gdata = case_graph(eng.current_case())
        text = graph_export(gdata, "json" if j else args.format)
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(f"Zapisano {args.output}: {len(gdata['nodes'])} węzłów, {len(gdata['edges'])} krawędzi")
        else:
            print(text)
    elif g == "report":
        r = build_report(eng, eng.current_case())
        out(r, j, lambda d: print(f"Raport: {d.get('out')} (status {d.get('status')})"))
    elif g == "sources":
        r = sources(args.query, args.repos, args.n)
        cols = ["kategoria", "nazwa", "licencja", "gwiazdki", "w_akita", "adres"] if args.repos else ["grupa", "nazwa", "adres"]
        out(r, j, lambda d: table(d, cols))
    else:
        return None
    return 0
