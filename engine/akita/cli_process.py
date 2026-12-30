"""CLI commands of the investigation process: status, board, tasks, plan, triage, verification,
tool suggestions, graph, report, sources. Counterparts of the HUB host methods (see PARITY)."""
from __future__ import annotations

import json
from pathlib import Path

from .board import COLUMNS, HYPOTHESIS_STATUS, INFO_GRADES, PIN_KINDS, SOURCE_GRADES, STAGES, VERDICTS, Board, suggest
from .core import AkitaError, Engine

# Host method (HUB) -> CLI command. A parity test makes sure every method has a counterpart.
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
            raise AkitaError(f"Parameter must be NAME=VALUE: {it!r}")
        k, v = it.split("=", 1)
        out[k.strip()] = v
    return out


def add_parsers(s) -> None:
    s.add_parser("status", help="case status in the investigation process (counterpart of the Board)")
    s.add_parser("board", help="board: tasks in columns and pinned items")
    s.add_parser("tui", help="full-screen text interface")

    t = s.add_parser("task", help="tasks on the board").add_subparsers(dest="cmd", required=True)
    ta = t.add_parser("add")
    ta.add_argument("title")
    ta.add_argument("--stage", default="recon", help="stage 0–7 or name (plan, recon, triage, …)")
    ta.add_argument("--tool", help="tool to run from the task")
    ta.add_argument("-p", "--param", action="append", default=[], metavar="NAME=VALUE")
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

    p = s.add_parser("pin", help="pinned board items").add_subparsers(dest="cmd", required=True)
    pa = p.add_parser("add")
    pa.add_argument("kind", choices=PIN_KINDS)
    pa.add_argument("label")
    pa.add_argument("--ref", default="", help="URL, evidence SHA-256, note file, coordinates…")
    p.add_parser("list")
    p.add_parser("rm").add_argument("id")

    pl = s.add_parser("plan", help="stage 0: research questions, scope, hypotheses").add_subparsers(dest="cmd", required=True)
    pl.add_parser("show")
    ps = pl.add_parser("set")
    ps.add_argument("--question", action="append", help="research question (repeatable; replaces the list)")
    ps.add_argument("--scope")
    ps.add_argument("--limits", help="legal and ethical limits")
    pl.add_parser("hypothesis", help="add a hypothesis").add_argument("text")
    ph = pl.add_parser("status", help="hypothesis status")
    ph.add_argument("id")
    ph.add_argument("status", choices=list(HYPOTHESIS_STATUS))

    tg = s.add_parser("triage", help="stage 2: triage – collect or not").add_subparsers(dest="cmd", required=True)
    tga = tg.add_parser("add")
    tga.add_argument("ref", help="URL or description of the finding")
    tga.add_argument("--label", default="")
    tga.add_argument("--source", default="")
    tg.add_parser("list")
    for name in ("collect", "reject"):
        x = tg.add_parser(name)
        x.add_argument("id")
        x.add_argument("reason", help="justification (relevance, proportionality, privacy)")

    v = s.add_parser("verify", help="stage 5: evidence verification card").add_subparsers(dest="cmd", required=True)
    v.add_parser("list")
    vs = v.add_parser("set")
    vs.add_argument("sha", help="evidence SHA-256 (min. 6 characters)")
    vs.add_argument("--source", choices=list(SOURCE_GRADES) + [x.lower() for x in SOURCE_GRADES], help="source reliability A–F")
    vs.add_argument("--info", choices=list(INFO_GRADES), help="information credibility 1–6")
    vs.add_argument("--file", help="file analysis (metadata, editing traces)")
    vs.add_argument("--content", help="content analysis (place, time, consistency)")
    vs.add_argument("--verdict", choices=list(VERDICTS))
    vs.add_argument("--note")

    sg = s.add_parser("suggest", help="detects the lead type and suggests tools")
    sg.add_argument("value")
    sg.add_argument("--run", type=int, metavar="N", help="run the N-th suggestion in the background (from 1)")
    sg.add_argument("--task", action="store_true", help="add suggestions as tasks on the board")

    gr = s.add_parser("graph", help="stage 6: case relation graph")
    gr.add_argument("--format", choices=["tree", "graphml", "dot", "json"], default="tree")
    gr.add_argument("-o", "--output", help="output file (default: screen)")

    s.add_parser("report", help="stage 7: case report (MD + HTML)")

    so = s.add_parser("sources", help="catalogue of OSINT services and open-source repositories")
    so.add_argument("query", nargs="?", default="")
    so.add_argument("--repos", action="store_true", help="repositories instead of services")
    so.add_argument("-n", type=int, default=40)


def _stage_line(st: dict) -> str:
    cells = []
    for i, s in enumerate(st["stages"]):
        mark = "▶" if s["id"] == st["stage"] else " "
        cells.append(f"{mark}{i} {s['name']} [{s['n']}]")
    return "  ".join(cells)


def print_status(st: dict) -> None:
    print(f"Case: {st['title']} ({st['case']})")
    print(BAR * 78)
    print(_stage_line(st))
    print(BAR * 78)
    c = st["columns"]
    print(f"Tasks: to do {c['todo']} · in progress {c['doing']} · established {c['done']} · pinned {st['pins']}")
    for j in st["jobs"]:
        print(f"  ⟳ {j.get('tool')} {j.get('id')} ({j.get('status')})")
    for w in st["warnings"]:
        print(f"  ! {w}")
    if st["log"]:
        print("Recent events:")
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
            print(f"   {t['id']}  {names.get(t['stage'], t['stage']):<14} {t['title']}{extra}{res}")
    print(f"■ Pinned ({len(d['pins'])})")
    for p in d["pins"]:
        print(f"   {p['id']}  {p['kind']:<8} {p['label']}  {p['ref']}")


def graph_export(g: dict, fmt: str) -> str:
    from xml.sax.saxutils import quoteattr
    if fmt == "json":
        return json.dumps(g, ensure_ascii=False, indent=2)
    if fmt == "dot":
        q = lambda s: '"' + str(s).replace('"', '\\"') + '"'  # noqa: E731
        lines = ["digraph akita {", "  node [shape=box, color=gray30, fontname=Arial];"]
        lines += [f"  {q(e['from'])} -> {q(e['to'])} [label={q(e['relation'])}];" for e in g["edges"]]
        return "\n".join(lines + ["}"]) + "\n"
    if fmt == "graphml":
        idx = {n["id"]: f"n{i}" for i, n in enumerate(g["nodes"])}
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">',
               '<key id="label" for="node" attr.name="label" attr.type="string"/>',
               '<key id="rel" for="edge" attr.name="relation" attr.type="string"/>',
               '<graph edgedefault="directed">']
        out += [f'<node id="{idx[n["id"]]}"><data key="label">{quoteattr(n["id"])[1:-1]}</data></node>' for n in g["nodes"]]
        out += [f'<edge source="{idx[e["from"]]}" target="{idx[e["to"]]}"><data key="rel">{quoteattr(e["relation"])[1:-1]}</data></edge>'
                for e in g["edges"] if e["from"] in idx and e["to"] in idx]
        return "\n".join(out + ["</graph>", "</graphml>"]) + "\n"
    # tree: nodes by descending degree, with outgoing relations
    by = {}
    for e in g["edges"]:
        by.setdefault(e["from"], []).append(e)
    lines = []
    for n in g["nodes"][:60]:
        if n["id"] not in by:
            continue
        lines.append(f"{n['id']}  (degree {n['degree']})")
        es = by[n["id"]]
        for i, e in enumerate(es[:25]):
            lines.append(f"  {'└' if i == len(es[:25]) - 1 else '├'}─{e['relation']}→ {e['to']}")
    return "\n".join(lines) if lines else "(no relations – run tools that return relations)"


def data_file(name: str) -> Path:
    return Path(__file__).parent / "data" / name


def sources(query: str = "", repos: bool = False, limit: int = 40) -> list[dict]:
    q = query.lower().strip()
    rows = []
    if repos:
        for g in json.loads(data_file("repos.json").read_text(encoding="utf-8")):
            for name, url, d, lic, stars, inp, integ in g["items"]:
                if not q or q in f"{name} {url} {d} {lic} {inp} {g['t']}".lower():
                    rows.append({"category": g["t"], "name": name, "license": lic, "stars": stars,
                                 "input": inp, "in_akita": integ, "url": url, "description": d})
    else:
        for g in json.loads(data_file("external.json").read_text(encoding="utf-8")):
            for name, url, d in g["items"]:
                if not q or q in f"{name} {url} {d} {g['t']}".lower():
                    rows.append({"group": g["t"], "name": name, "url": url, "description": d})
    return rows[:limit] if limit else rows


def build_report(eng: Engine, case: str) -> dict:
    from . import runner
    return runner.run_tool(eng, "report", {}, case=case)


def run_process(args, eng: Engine, out, table) -> int | None:
    """Returns an exit code, or None when the command does not belong to this module."""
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
            out(r, j, lambda d: print(f"Task added {d['id']}: {d['title']}"))
        elif cmd == "list":
            out(b.full()["tasks"], j, lambda d: table(d, ["id", "column", "stage", "title", "tool", "result"]))
        elif cmd == "move":
            out(b.task_update(args.id, column=args.column), j, lambda d: print(f"{d['id']} → {COLUMNS[d['column']]}"))
        elif cmd == "stage":
            out(b.task_update(args.id, stage=args.stage), j, lambda d: print(f"{d['id']} → stage {d['stage']}"))
        elif cmd == "done":
            out(b.task_update(args.id, column="done", result=args.result or None), j, lambda d: print(f"{d['id']} → Established"))
        elif cmd == "run":
            out(b.task_run(args.id, args.route), j, lambda d: print(f"{d['id']} → In progress, run {d['job']}"))
        elif cmd == "rm":
            out(b.task_delete(args.id), j, lambda d: print(f"Deleted {d['deleted']}"))
    elif g == "pin":
        b = Board(eng)
        if cmd == "add":
            out(b.pin_add(args.kind, args.label, args.ref), j, lambda d: print(f"Pinned {d['id']}"))
        elif cmd == "list":
            out(b.load()["pins"], j, lambda d: table(d, ["id", "kind", "label", "ref"]))
        elif cmd == "rm":
            out(b.pin_delete(args.id), j, lambda d: print(f"Unpinned {d['deleted']}"))
    elif g == "plan":
        b = Board(eng)
        def show(pl):
            print("Research questions:")
            for i, q in enumerate(pl["questions"], 1):
                print(f"  {i}. {q}")
            print(f"Scope: {pl['scope'] or '—'}\nLimits: {pl['limits'] or '—'}\nHypotheses:")
            for h in pl["hypotheses"]:
                print(f"  {h['id']}  [{h['status']}] {h['text']}")
        if cmd == "show":
            out(b.load()["plan"], j, show)
        elif cmd == "set":
            out(b.plan_set(args.question, args.scope, args.limits), j, show)
        elif cmd == "hypothesis":
            out(b.plan_set(hypothesis=args.text), j, show)
        elif cmd == "status":
            out(b.hypothesis_set(args.id, args.status), j, lambda d: print(f"{d['id']} → {d['status']}"))
    elif g == "triage":
        b = Board(eng)
        if cmd == "add":
            out(b.triage_add(args.ref, args.label, args.source), j, lambda d: print(f"Awaiting triage: {d['id']} {d['label']}"))
        elif cmd == "list":
            out(b.load()["triage"], j, lambda d: table(d, ["id", "status", "label", "ref", "reason"]))
        else:
            r = b.triage_decide(args.id, cmd if cmd == "collect" else "reject", args.reason)
            out(r, j, lambda d: print(f"{d['id']} → {d['status']}" + (" (preservation task added)" if d["status"] == "collect" else "")))
    elif g == "verify":
        b = Board(eng)
        if cmd == "list":
            d = b.load()["verify"]
            ev = eng.list_evidence(b.case)
            rows = [{"sha256": e["sha256"][:16], "file": e.get("original_name", ""),
                     "grade": (d.get(e["sha256"], {}).get("source", "") + d.get(e["sha256"], {}).get("info", "")) or "—",
                     "verdict": d.get(e["sha256"], {}).get("verdict", "no card")} for e in ev]
            out(rows, j, lambda r: table(r, ["sha256", "grade", "verdict", "file"]))
        else:
            r = b.verify_set(args.sha, args.source, args.info, args.file, args.content, args.verdict, args.note)
            out(r, j, lambda d: print(f"{d['sha256'][:16]}…  grade {d['source'] or '?'}{d['info'] or '?'}  verdict: {d['verdict']}"))
    elif g == "suggest":
        r = suggest(args.value)
        if args.task or args.run:
            b = Board(eng)
            if args.task:
                r["tasks"] = [b.task_add(f"{t['title']}: {r['value']}", "recon", t["tool"], t["input"]) for t in r["tools"]]
            if args.run:
                if not 1 <= args.run <= len(r["tools"]):
                    raise AkitaError(f"Give a number 1–{len(r['tools'])}")
                t = r["tools"][args.run - 1]
                task = b.task_add(f"{t['title']}: {r['value']}", "recon", t["tool"], t["input"])
                r["started"] = b.task_run(task["id"])
        def show(d):
            print(f"Type: {', '.join(d['types']) or 'not recognised'}")
            for i, t in enumerate(d["tools"], 1):
                print(f"  {i:>2}. {t['tool']:<14} {t['title']}{'' if t['available'] else '  (needs installing)'}")
            if d.get("started"):
                print(f"Started: run {d['started']['job']} (task {d['started']['id']})")
            if d.get("tasks"):
                print(f"Added {len(d['tasks'])} tasks to the board.")
        out(r, j, show)
    elif g == "graph":
        from .t.report import case_graph
        gdata = case_graph(eng.current_case())
        text = graph_export(gdata, "json" if j else args.format)
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(f"Saved {args.output}: {len(gdata['nodes'])} nodes, {len(gdata['edges'])} edges")
        else:
            print(text)
    elif g == "report":
        r = build_report(eng, eng.current_case())
        out(r, j, lambda d: print(f"Report: {d.get('out')} (status {d.get('status')})"))
    elif g == "sources":
        r = sources(args.query, args.repos, args.n)
        cols = ["category", "name", "license", "stars", "in_akita", "url"] if args.repos else ["group", "name", "url"]
        out(r, j, lambda d: table(d, cols))
    else:
        return None
    return 0
