"""AKITA native messaging host for LibreWolf.

Protocol: every message is a 4-byte length (uint32, native byte order) + UTF-8 JSON.
Request:  {"id": 1, "method": "case.list", "params": {...}}
Response: {"id": 1, "ok": true, "result": ...} or {"id": 1, "ok": false, "error": "..."}

The host opens no ports; it works only over stdin/stdout of the process started by the browser.
"""
from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

from . import __version__
from .core import AkitaError, Engine, safe_filename

HOST_NAME = "com.akita.engine"
EXTENSION_IDS = ["hub@akita-cat"]
MAX_IN = 64 * 1024 * 1024     # browser limit for messages to the host
MAX_OUT = 1024 * 1024         # browser limit for messages from the host
BLOCKED_CLI = {"shell", "host"}


# ------------------------------------------------------------------ frames
def read_message(stream) -> dict | None:
    raw = stream.read(4)
    if len(raw) < 4:
        return None
    (n,) = struct.unpack("=I", raw)
    if n > MAX_IN:
        raise AkitaError(f"Message too large: {n} B")
    return json.loads(stream.read(n).decode("utf-8"))


def encode_message(obj: dict) -> bytes:
    data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    if len(data) > MAX_OUT:
        data = json.dumps({"id": obj.get("id"), "ok": False,
                           "error": f"Response too large ({len(data)} B); narrow the query"}).encode("utf-8")
    return struct.pack("=I", len(data)) + data


# ------------------------------------------------------------------ notes
def _note_path(eng: Engine, case: str, rel: str) -> Path:
    base = eng._notes_dir(case).resolve()
    p = (base / rel).resolve()
    if base != p and base not in p.parents:
        raise AkitaError("Path is outside the case notes folder")
    if p.suffix.lower() != ".md":
        raise AkitaError("The notebook supports .md files only")
    return p


def _rel(eng: Engine, case: str, file: str) -> str:
    base = eng._notes_dir(case).resolve()
    return Path(file).resolve().relative_to(base).as_posix()


# ------------------------------------------------------------------ CLI in the HUB console
def cli_exec(eng: Engine, line: str) -> dict:
    import shlex
    from .cli import build_parser, run
    argv = shlex.split(line, posix=True)
    if argv and argv[0] == "akita":
        argv = argv[1:]
    if not argv:
        return {"code": 0, "stdout": "", "stderr": ""}
    if argv[0] in BLOCKED_CLI:
        return {"code": 1, "stdout": "", "stderr": f"Command '{argv[0]}' is not available from the browser"}
    o, e = io.StringIO(), io.StringIO()
    code = 0
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        try:
            code = run(build_parser().parse_args(argv), eng)
        except SystemExit as x:
            code = x.code if isinstance(x.code, int) else 0
        except AkitaError as x:
            print(f"akita: {x}", file=sys.stderr)
            code = 1
    return {"code": code, "stdout": o.getvalue(), "stderr": e.getvalue()}


# ------------------------------------------------------------------ methods
def dispatch(eng: Engine, method: str, p: dict):
    from . import runner
    case = lambda: p.get("case") or eng.current_case()  # noqa: E731
    if method == "ping":
        return {"name": "akita-engine", "version": __version__, "home": str(eng.paths.home),
                "case": eng.current_case(required=False)}
    if method == "case.list":
        return eng.list_cases()
    if method == "case.new":
        return eng.new_case(p["title"])
    if method == "case.use":
        return eng.use_case(p["slug"])
    if method == "case.graph":
        from .t.report import case_graph
        return case_graph(p.get("case") or eng.current_case())
    if method == "case.show":
        s = case()
        return {**eng.get_case(s), "evidence": len(eng.list_evidence(s)),
                "notes": len(eng.list_notes(s)), "log_entries": len(eng.log_entries(s))}
    if method == "evidence.list":
        return eng.list_evidence(case())
    if method == "evidence.verify":
        return eng.verify_evidence()
    if method == "evidence.add":
        data = base64.b64decode(p["data_b64"])
        name = safe_filename(p.get("name") or "evidence.bin")
        with tempfile.TemporaryDirectory(prefix="akita-") as d:
            f = Path(d) / name
            f.write_bytes(data)
            return eng.add_evidence(f, p.get("source"), case())
    if method == "log.list":
        return eng.log_entries(None if p.get("all") else case(), p.get("limit", 200))
    if method == "log.verify":
        return eng.log_verify()
    if method == "log.add":
        return eng.log(p["action"], p.get("params"), case=case(), tool=p.get("tool", "akita-hub"),
                       tool_version=p.get("tool_version", __version__))
    if method == "note.list":
        s = case()
        return [{**n, "rel": n["file"]} for n in eng.list_notes(s)]
    if method == "note.read":
        s = case()
        return {"rel": p["rel"], "text": _note_path(eng, s, p["rel"]).read_text(encoding="utf-8")}
    if method == "note.write":
        s = case()
        _note_path(eng, s, p["rel"])
        return eng._write_note(s, p["rel"], p["text"], "note.edit")
    if method == "note.new":
        s = case()
        r = eng.new_note(p["title"], p.get("body", ""), s)
        return {**r, "rel": _rel(eng, s, r["file"])}
    if method == "note.journal":
        return eng.journal(p["text"], case())
    if method == "tool.list":
        return runner.list_tools()
    if method == "tool.run":
        r = runner.run_tool(eng, p["tool"], p.get("input", {}), case=case(), route=p.get("route"))
        r["exit"] = r.get("exit")
        return r
    if method == "tool.start":
        return runner.start_job(eng, p["tool"], p.get("input", {}), case=case(), route=p.get("route"))
    if method == "tool.status":
        return runner.job_status(p["job"], tail=p.get("tail", 16000))
    if method == "tool.jobs":
        return runner.list_jobs(eng.current_case(required=False), p.get("limit", 50))
    if method == "tool.result":
        from pathlib import Path as _P
        from .preview import job_result
        return job_result(_P(runner.job_status(p["job"], tail=0)["out"]), p.get("file"))
    if method == "tool.cancel":
        return runner.cancel_job(p["job"])
    if method == "tool.install":
        return runner.install_in_background(p["tool"])
    if method == "stamp.log":
        from .tsa import stamp_log_head
        return stamp_log_head(eng, p.get("tsa", "freetsa"))
    if method == "stamp.list":
        from .tsa import list_stamps
        return list_stamps(eng, eng.current_case(required=False))
    if method == "stamp.verify":
        from .tsa import verify_all
        return verify_all(eng, eng.current_case(required=False))
    if method == "secret.list":
        from .secrets import list_secrets
        return list_secrets()
    if method == "secret.set":
        from .secrets import set_secret
        return set_secret(p["group"], p["name"], p["value"])
    if method == "secret.delete":
        from .secrets import delete_secret
        return delete_secret(p["group"], p["name"])
    if method.split(".")[0] in ("board", "task", "pin", "plan", "triage", "verify") or method in ("suggest", "sources", "report.build"):
        return process_dispatch(eng, method, p, case())
    if method == "cli.exec":
        return cli_exec(eng, p["line"])
    raise AkitaError(f"Unknown method: {method}")


def process_dispatch(eng: Engine, method: str, p: dict, case: str):
    from .board import Board, suggest
    if method == "suggest":
        return suggest(p["value"])
    if method == "sources":
        from .cli_process import sources
        return sources(p.get("query", ""), bool(p.get("repos")), p.get("limit", 0))
    if method == "report.build":
        from .cli_process import build_report
        return build_report(eng, case)
    b = Board(eng, case)
    calls = {
        "board.get": lambda: b.full(),
        "board.status": lambda: b.status(),
        "task.add": lambda: b.task_add(p["title"], p.get("stage", "recon"), p.get("tool"), p.get("input"),
                                       p.get("column", "todo"), p.get("note", "")),
        "task.update": lambda: b.task_update(p["id"], **{k: p.get(k) for k in ("title", "column", "stage", "note", "result")}),
        "task.delete": lambda: b.task_delete(p["id"]),
        "task.run": lambda: b.task_run(p["id"], p.get("route")),
        "pin.add": lambda: b.pin_add(p["kind"], p["label"], p.get("ref", "")),
        "pin.delete": lambda: b.pin_delete(p["id"]),
        "plan.set": lambda: b.plan_set(p.get("questions", p.get("pytania")), p.get("scope", p.get("zakres")), p.get("limits", p.get("ograniczenia")), p.get("hypothesis", p.get("hipoteza"))),
        "plan.hypothesis": lambda: b.hypothesis_set(p["id"], p["status"]),
        "triage.add": lambda: b.triage_add(p["ref"], p.get("label", ""), p.get("source", "")),
        "triage.decide": lambda: b.triage_decide(p["id"], p["decision"], p.get("reason", "")),
        "verify.set": lambda: b.verify_set(p["sha"], p.get("source"), p.get("info"), p.get("file"), p.get("content"),
                                           p.get("verdict"), p.get("note")),
    }
    if method not in calls:
        raise AkitaError(f"Unknown method: {method}")
    return calls[method]()


def serve(stdin=None, stdout=None) -> int:
    if os.name == "nt":
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(), os.O_BINARY)
        msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    eng = Engine(actor=None)
    try:
        while True:
            try:
                msg = read_message(stdin)
            except Exception as e:  # corrupted frame — exit, the browser will restart the host
                stdout.write(encode_message({"id": None, "ok": False, "error": f"Frame error: {e}"}))
                stdout.flush()
                return 1
            if msg is None:
                return 0
            mid = msg.get("id")
            try:
                res = dispatch(eng, str(msg.get("method", "")), msg.get("params") or {})
                reply = {"id": mid, "ok": True, "result": res}
            except (AkitaError, KeyError, ValueError, OSError) as e:
                reply = {"id": mid, "ok": False, "error": f"{type(e).__name__}: {e}" if not isinstance(e, AkitaError) else str(e)}
            stdout.write(encode_message(reply))
            stdout.flush()
    finally:
        eng.close()


# ------------------------------------------------------------------ registration
REG_KEYS = [r"Software\LibreWolf\NativeMessagingHosts", r"Software\Mozilla\NativeMessagingHosts"]


def host_dir() -> Path:
    from .core import Paths
    return Paths.resolve().home / "host"


def install() -> dict:
    d = host_dir()
    d.mkdir(parents=True, exist_ok=True)
    py = Path(sys.executable)
    pyw = py.with_name("python.exe")
    launcher = d / ("akita-host.bat" if os.name == "nt" else "akita-host")
    if os.name == "nt":
        launcher.write_text(f'@echo off\r\n"{pyw if pyw.exists() else py}" -u -m akita.host %*\r\n', encoding="ascii")
    else:
        launcher.write_text(f'#!/bin/sh\nexec "{py}" -u -m akita.host "$@"\n', encoding="utf-8")
        launcher.chmod(0o755)
    manifest = {"name": HOST_NAME, "description": "AKITA engine", "path": str(launcher),
                "type": "stdio", "allowed_extensions": EXTENSION_IDS}
    mf = d / f"{HOST_NAME}.json"
    mf.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    keys = []
    if os.name == "nt":
        import winreg
        for k in REG_KEYS:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{k}\\{HOST_NAME}") as h:
                winreg.SetValueEx(h, "", 0, winreg.REG_SZ, str(mf))
            keys.append(f"HKCU\\{k}\\{HOST_NAME}")
    else:
        for base in ("~/.librewolf/native-messaging-hosts", "~/.mozilla/native-messaging-hosts"):
            t = Path(base).expanduser()
            t.mkdir(parents=True, exist_ok=True)
            (t / mf.name).write_text(mf.read_text(encoding="utf-8"), encoding="utf-8")
            keys.append(str(t / mf.name))
    return {"manifest": str(mf), "launcher": str(launcher), "registered": keys}


def uninstall() -> dict:
    removed = []
    if os.name == "nt":
        import winreg
        for k in REG_KEYS:
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, f"{k}\\{HOST_NAME}")
                removed.append(k)
            except FileNotFoundError:
                pass
    return {"removed": removed}


def status() -> dict:
    mf = host_dir() / f"{HOST_NAME}.json"
    reg = {}
    if os.name == "nt":
        import winreg
        for k in REG_KEYS:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{k}\\{HOST_NAME}") as h:
                    reg[k] = winreg.QueryValue(h, None)
            except FileNotFoundError:
                reg[k] = None
    return {"manifest": str(mf), "manifest_exists": mf.exists(), "registry": reg}


if __name__ == "__main__":
    sys.exit(serve())
