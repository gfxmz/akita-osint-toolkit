"""The `akita` CLI: cases, evidence, LogVault, notes, tools, timestamps, secrets and the investigation process."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import AkitaError, Engine


def out(data, as_json: bool, human=None) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif human:
        human(data)
    else:
        print(data)


def table(rows: list[dict], cols: list[str]) -> None:
    if not rows:
        print("(none)")
        return
    w = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    print("  ".join(c.ljust(w[c]) for c in cols))
    for r in rows:
        print("  ".join(str(r.get(c, "") if r.get(c) is not None else "").ljust(w[c]) for c in cols))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="akita", description="AKITA — Advanced Kit for Intelligence & Threat Analysis")
    p.add_argument("--json", action="store_true", help="output as JSON")
    p.add_argument("--version", action="version", version=f"akita {__version__}")
    s = p.add_subparsers(dest="group", required=True)

    c = s.add_parser("case", help="cases").add_subparsers(dest="cmd", required=True)
    c.add_parser("new").add_argument("title")
    c.add_parser("use").add_argument("slug")
    c.add_parser("list")
    c.add_parser("show")

    e = s.add_parser("evidence", help="evidence").add_subparsers(dest="cmd", required=True)
    ea = e.add_parser("add")
    ea.add_argument("path")
    ea.add_argument("--source", help="where the file comes from (URL, description)")
    e.add_parser("list")
    e.add_parser("verify")

    l = s.add_parser("log", help="LogVault").add_subparsers(dest="cmd", required=True)
    ll = l.add_parser("list")
    ll.add_argument("--all", action="store_true", help="all cases")
    ll.add_argument("-n", type=int, default=20)
    l.add_parser("verify")
    l.add_parser("export")

    n = s.add_parser("note", help="Markdown notes").add_subparsers(dest="cmd", required=True)
    n.add_parser("add", help="entry in today's journal").add_argument("text")
    nn = n.add_parser("new", help="new note")
    nn.add_argument("title")
    nn.add_argument("--body", default="")
    n.add_parser("list")
    n.add_parser("show", help="print a note").add_argument("rel")
    n.add_parser("edit", help="open a note in an editor (EDITOR or Notepad)").add_argument("rel")

    t = s.add_parser("tool", help="tool Runner").add_subparsers(dest="cmd", required=True)
    t.add_parser("list")
    t.add_parser("info").add_argument("tool")
    t.add_parser("install").add_argument("tool")
    for name in ("run", "start"):
        tr = t.add_parser(name, help="run = foreground, start = background job")
        tr.add_argument("tool")
        tr.add_argument("value", nargs="?", help="value of the first parameter")
        tr.add_argument("-p", "--param", action="append", default=[], metavar="NAME=VALUE",
                        help="parameter (lists/lines: comma separated values; files: path)")
        tr.add_argument("--route", choices=["direct", "proxy", "tor", "none"],
                        help="traffic route (default: the first one allowed for the tool)")
    t.add_parser("jobs")
    t.add_parser("status").add_argument("job")
    t.add_parser("cancel").add_argument("job")
    trs = t.add_parser("result", help="run result as a table")
    trs.add_argument("job")
    trs.add_argument("--file", help="file in the run folder (default: the first data file)")
    trs.add_argument("-n", type=int, default=30, help="number of rows")
    t.add_parser("login", help="tool login (e.g. Telegram) storing the session as a secret").add_argument("tool")

    st = s.add_parser("stamp", help="RFC 3161 timestamps").add_subparsers(dest="cmd", required=True)
    for name, hlp in (("log", "timestamp the LogVault head"), ("file", "timestamp a file or evidence item (path or SHA-256)")):
        sp = st.add_parser(name, help=hlp)
        if name == "file":
            sp.add_argument("target")
        sp.add_argument("--tsa", default="freetsa", help="freetsa | digicert | sectigo")
    st.add_parser("list")
    st.add_parser("verify")

    sc = s.add_parser("secret", help="tool secrets (Windows Credential Manager)").add_subparsers(dest="cmd", required=True)
    ss = sc.add_parser("set")
    ss.add_argument("group")
    ss.add_argument("name")
    ss.add_argument("--value", help="(not recommended) value on the command line; default: prompt without echo")
    sc.add_parser("list")
    sd = sc.add_parser("delete")
    sd.add_argument("group")
    sd.add_argument("name")

    h = s.add_parser("host", help="host LibreWolf (native messaging)").add_subparsers(dest="cmd", required=True)
    for x in ("install", "uninstall", "status"):
        h.add_parser(x)

    d = s.add_parser("docs", help="documentation: table of contents, a page, or search")
    d.add_argument("topic", nargs="*", help="page path, tool id, stage (name or 0-7), title fragment; "
                                             "'search <phrase>'; 'path'")
    d.add_argument("-n", type=int, default=10, help="number of search results")
    d.add_argument("--raw", action="store_true", help="print the Markdown source")

    s.add_parser("shell", help="interactive AKITA console (advanced)")
    from .cli_process import add_parsers
    add_parsers(s)
    return p


def run(args, eng: Engine) -> int:
    j = args.json
    g, cmd = args.group, getattr(args, "cmd", None)
    from .cli_process import run_process
    rc = run_process(args, eng, out, table)
    if rc is not None:
        return rc
    if g == "case":
        if cmd == "new":
            r = eng.new_case(args.title)
            out(r, j, lambda d: print(f"Case created and activated: {d['slug']}"))
        elif cmd == "use":
            r = eng.use_case(args.slug)
            out(r, j, lambda d: print(f"Active case: {d['slug']}"))
        elif cmd == "list":
            out(eng.list_cases(), j, lambda d: table([{**x, "active": "*" if x["active"] else ""} for x in d],
                                                      ["active", "slug", "title", "created", "status"]))
        elif cmd == "show":
            slug = eng.current_case()
            r = {**eng.get_case(slug), "evidence": len(eng.list_evidence(slug)),
                 "notes": len(eng.list_notes(slug)), "log_entries": len(eng.log_entries(slug))}
            out(r, j, lambda d: [print(f"{k}: {v}") for k, v in d.items()])
    elif g == "evidence":
        if cmd == "add":
            r = eng.add_evidence(args.path, args.source)
            out(r, j, lambda d: print(("Already in the case: " if d["duplicate"] else "Evidence added: ") + f"{d['name']}  SHA-256 {d['sha256']}"))
        elif cmd == "list":
            out(eng.list_evidence(), j, lambda d: table(d, ["added", "sha256", "size", "original_name", "source"]))
        elif cmd == "verify":
            r = eng.verify_evidence()
            out(r, j, lambda d: print(f"Evidence: {d['files']} files — " + ("OK" if d["ok"] else f"PROBLEMS: {d['problems']}")))
            return 0 if r["ok"] else 2
    elif g == "log":
        if cmd == "list":
            case = None if args.all else eng.current_case()
            out(eng.log_entries(case, args.n), j, lambda d: table(d, ["seq", "ts", "case_slug", "action", "tool", "result_sha"]))
        elif cmd == "verify":
            r = eng.log_verify()
            out(r, j, lambda d: print(f"LogVault: {d['entries']} entries, head {d['head'][:16]}… — " + ("OK" if d["ok"] else f"PROBLEMS: {d['problems']}")))
            return 0 if r["ok"] else 2
        elif cmd == "export":
            print(json.dumps(eng.log_entries(), ensure_ascii=False, indent=2))
    elif g == "note":
        if cmd in ("show", "edit"):
            from .host import _note_path
            f = _note_path(eng, eng.current_case(), args.rel)
            if cmd == "show":
                print(f.read_text(encoding="utf-8"))
            else:
                import os, subprocess
                before = f.read_text(encoding="utf-8")
                subprocess.run([os.environ.get("EDITOR") or ("notepad" if os.name == "nt" else "nano"), str(f)])
                after = f.read_text(encoding="utf-8")
                if after != before:
                    eng._write_note(eng.current_case(), args.rel, after, "note.edit")
                    print(f"Saved changes to {args.rel} (LogVault)")
            return 0
        if cmd == "add":
            out(eng.journal(args.text), j, lambda d: print(f"Saved in the journal: {d['file']}"))
        elif cmd == "new":
            out(eng.new_note(args.title, args.body), j, lambda d: print(f"Note created: {d['file']}"))
        elif cmd == "list":
            out(eng.list_notes(), j, lambda d: table(d, ["file", "size"]))
    elif g == "tool":
        from . import runner
        if cmd == "list":
            out(runner.list_tools(), j, lambda d: table([{**x, "available": "yes" if x["available"] else "NO"} for x in d],
                                                        ["id", "group", "available", "title"]))
        elif cmd == "info":
            t = next((x for x in runner.list_tools() if x["id"] == args.tool), None)
            if not t:
                raise AkitaError(f"No tool {args.tool}")
            def show_info(d):
                print(f"{d['id']} — {d['title']}\n{d['description']}\n")
                print("installed: " + ("yes" if d["available"] else f"NO  ({d['install']})"))
                if d["source"]:
                    print(f"source: {d['source']['repo']} @ {d['source']['commit'][:12]}")
                if d["secrets"]:
                    print(f"secrets (group {d['secret_group']}): {', '.join(d['secrets'])}")
                print("parameters:")
                for p in d["params"]:
                    extra = p.get("choices") or p.get("kind", "")
                    print(f"  -p {p['name']}=…  {p.get('label', '')}  {'[required]' if p.get('required') else ''} "
                          f"{'default ' + str(p['default']) if 'default' in p else ''} {extra}")
                print(f"docs: akita docs {d['id']}")
            out(t, j, show_info)
        elif cmd == "install":
            out(runner.install_tool(args.tool, log=(lambda m: None) if j else (lambda m: print(m.splitlines()[0]))), j,
                lambda d: print(f"Installed {d['tool']}" + (f" ({(d.get('commit') or d.get('version') or '')[:12]}) in {d['path']}" if d.get("path") else "")))
        elif cmd in ("run", "start"):
            vals = {}
            if args.value is not None:
                vals["value"] = args.value
            for kv in args.param:
                k, _, v = kv.partition("=")
                vals[k.strip()] = v
            if cmd == "start":
                r = runner.start_job(eng, args.tool, vals, route=args.route)
                out(r, j, lambda d: print(f"Background job: {d['id']}\nProgress: akita tool status {d['id']}"))
            else:
                r = runner.run_tool(eng, args.tool, vals, stream=None if j else (lambda s: print(s, end="")), route=args.route)
                def show(d):
                    if d["stderr"].strip() and d["exit"]:
                        print(d["stderr"])
                    print(f"--- {d['tool']}: {d['status']} (exit {d['exit']}) {d['seconds']} s, files {d['files']}, "
                          f"manifest {d['manifest_sha'][:16]}…, LogVault #{d['log_seq']}\n    {d['out']}")
                out(r, j, show)
                return 0 if r["exit"] == 0 else 3
        elif cmd == "jobs":
            out(runner.list_jobs(eng.current_case(required=False)), j,
                lambda d: table(d, ["id", "status", "exit", "files", "seconds"]))
        elif cmd == "status":
            r = runner.job_status(args.job)
            out(r, j, lambda d: print(f"{d['id']}: {d['status']} exit={d.get('exit')} files={d.get('files')}\n{d['out']}\n"
                                      f"--- latest output ---\n{d['stdout'][-3000:]}{d['stderr'][-1500:]}"))
        elif cmd == "result":
            from pathlib import Path as _P
            from .preview import job_result
            r = job_result(_P(runner.job_status(args.job, tail=0)["out"]), args.file)

            def show_res(d):
                if not d["table"]:
                    print("No data files (CSV/JSON/JSONL) in this run.")
                    return
                tb = d["table"]
                print("files: " + ", ".join(f["rel"] for f in d["files"]) + f"\n--- {d['file']}")
                for k, v in tb["summary"].items():
                    print(f"{k}: {v}")
                cols = tb["columns"][:8]
                table([{c: (row[i] if i < len(row) else "")[:40] for i, c in enumerate(cols)}
                       for row in tb["rows"][:args.n]], cols)
                print(f"--- {min(args.n, len(tb['rows']))} of {tb['total']} rows, {len(tb['columns'])} columns")
            out(r, j, show_res)
        elif cmd == "cancel":
            out(runner.cancel_job(args.job), j, lambda d: print(f"{d['id']}: {d['status']}"))
        elif cmd == "login":
            import getpass
            import subprocess
            from .secrets import get_secret, set_secret
            t = runner.get_tool(args.tool)
            lg = t.get("login")
            if not lg:
                raise AkitaError(f"{args.tool} does not need a login")
            if not runner.installed(t):
                runner.install_tool(args.tool)
            grp = t.get("secret_group") or args.tool
            env = dict(__import__("os").environ)
            for s_ in t.get("secrets", []):
                v = get_secret(grp, s_["name"])
                if v:
                    env[s_["name"]] = v
                elif s_.get("required"):
                    raise AkitaError(f"First run: akita secret set {grp} {s_['name']}")
            argv = [a.replace("{venv_python}", str(runner.venv_python(t))).replace("{src}", str(runner.src_dir(t)))
                    for a in lg["argv"]]
            print(lg.get("hint", ""))
            subprocess.run(argv, cwd=runner.src_dir(t), env=env)
            val = getpass.getpass(f"Paste {lg['stores']} (no echo, Enter = skip): ").strip().strip("'\"")
            if val:
                set_secret(grp, lg["stores"], val)
                print(f"Stored {lg['stores']} in the Credential Manager (AKITA/{grp}/{lg['stores']}).")
    elif g == "stamp":
        from . import tsa
        def show_stamp(d):
            cv = {True: "TSA signature verified (OpenSSL)", False: "SIGNATURE INVALID", None: "signature not verified"}
            print(f"Timestamp {d['tsa']}: {d['gen_time']} UTC for {d['target_sha'][:16]}… — {cv[d['crypto_verified']]}\n"
                  f".tsr file: evidence {d['tsr_sha'][:16]}…, LogVault #{d['log_seq']}")
        if cmd == "log":
            out(tsa.stamp_log_head(eng, args.tsa), j, show_stamp)
        elif cmd == "file":
            out(tsa.stamp_file(eng, args.target, args.tsa), j, show_stamp)
        elif cmd == "list":
            out(tsa.list_stamps(eng, eng.current_case(required=False)), j,
                lambda d: table(d, ["seq", "gen_time", "label", "tsa", "crypto_verified", "target_sha"]))
        elif cmd == "verify":
            r = tsa.verify_all(eng, eng.current_case(required=False))
            out(r, j, lambda d: table(d, ["seq", "gen_time", "label", "tsa", "ok", "crypto"]))
            return 0 if all(x["ok"] for x in r) else 2
    elif g == "secret":
        from . import secrets as sec
        if cmd == "set":
            import getpass
            val = args.value if args.value is not None else getpass.getpass(f"{args.group}/{args.name}: ")
            out(sec.set_secret(args.group, args.name, val), j, lambda d: print(f"Stored AKITA/{d['group']}/{d['name']}"))
        elif cmd == "list":
            out(sec.list_secrets(), j, lambda d: table(d, ["group", "name"]))
        elif cmd == "delete":
            out(sec.delete_secret(args.group, args.name), j, lambda d: print("Deleted" if d["deleted"] else "No such secret"))
    elif g == "host":
        from . import host
        r = {"install": host.install, "uninstall": host.uninstall, "status": host.status}[cmd]()
        out(r, j, lambda d: print(json.dumps(d, ensure_ascii=False, indent=2)))
    elif g == "docs":
        from . import docs
        words = args.topic
        if not words:
            out(docs.toc(), j, docs.print_toc)
        elif words[0] == "path":
            out({"path": str(docs.docs_dir())}, j, lambda d: print(d["path"]))
        elif words[0] == "search" and len(words) > 1:
            r = docs.search(" ".join(words[1:]), args.n)
            out(r, j, lambda d: [print(f"{x['path']}  —  {x['title']}\n    {x['fragment']}\n") for x in d] if d
                else print("No results"))
        else:
            r = docs.read(" ".join(words))
            def show_page(d):
                text = d["markdown"] if args.raw else docs.render_text(d["markdown"])
                text += f"\n[{d['path']}]\n"
                if sys.stdout.isatty():
                    import pydoc
                    pydoc.pager(text)
                else:
                    print(text, end="")
            out(r, j, show_page)
    elif g == "shell":
        from .shell import Shell
        Shell(eng).cmdloop()
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    eng = Engine()
    try:
        return run(args, eng)
    except AkitaError as e:
        print(f"akita: {e}", file=sys.stderr)
        return 1
    finally:
        eng.close()


if __name__ == "__main__":
    sys.exit(main())
