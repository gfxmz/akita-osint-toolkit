"""Runner AKITA.

- Uruchamia wyĹ‚Ä…cznie narzÄ™dzia z listy dozwolonych (tools.json + %AKITA_HOME%/narzedzia.json), bez powĹ‚oki.
- KaĹĽdy parametr ma wzorzec walidacji; wartoĹ›ci trafiajÄ… do procesu jako osobne argumenty.
- NarzÄ™dzia zewnÄ™trzne instalowane sÄ… z repozytorium git na PRZYPIÄTYM commicie, kaĹĽde we wĹ‚asnym venv.
- KaĹĽde uruchomienie dostaje wĹ‚asny folder wynikĂłw; wszystkie powstaĹ‚e pliki stajÄ… siÄ™ dowodami (SHA-256),
  a manifest przebiegu jest wiÄ…zany z wpisem LogVault (result_sha).
- Sekrety (klucze API, sesje) idÄ… z MenedĹĽera poĹ›wiadczeĹ„ do zmiennych Ĺ›rodowiskowych procesu, nigdy do logu.
- DĹ‚ugie przebiegi dziaĹ‚ajÄ… jako zadania w tle (`start_job`), stan w %AKITA_HOME%/zadania/<id>.json.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .core import AkitaError, Engine, Paths, now, safe_filename, sha256_file

BUILTIN = Path(__file__).with_name("tools.json")
TRUE = {"1", "true", "tak", "on", "yes"}
PH = re.compile(r"\{([a-z_]+)(?:\.(dir))?\}")


# ------------------------------------------------------------------ rejestr
def home() -> Path:
    return Paths.resolve().home


def load_registry() -> dict:
    tools = json.loads(BUILTIN.read_text(encoding="utf-8"))["tools"]
    user = home() / "narzedzia.json"
    if user.exists():
        for k, v in json.loads(user.read_text(encoding="utf-8")).get("tools", {}).items():
            tools[k] = {**v, "user": True}
    return tools


def get_tool(tool: str) -> dict:
    reg = load_registry()
    if tool not in reg:
        raise AkitaError(f"NarzÄ™dzie spoza listy dozwolonych: {tool}")
    return reg[tool]


def src_dir(t: dict) -> Path | None:
    s = t.get("source")
    if s:
        name = s["repo"].rstrip("/").split("/")[-1].removesuffix(".git")
        return home() / "narzedzia" / f"{name}-{s['commit'][:12]}"
    pp = t.get("pypi")
    if pp:  # pakiet z PyPI w przypiÄ™tej wersji, wĹ‚asny venv
        return home() / "narzedzia" / f"pypi-{pp['package'].lower()}-{pp['version']}"
    return None


def venv_python(t: dict) -> Path | None:
    d = src_dir(t)
    if not d:
        return None
    return d / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def installed(t: dict) -> bool:
    if t.get("source") or t.get("pypi"):
        return (src_dir(t) / ".akita-ok").exists()
    req = t.get("requires") or {}
    return not req.get("module") or importlib.util.find_spec(req["module"]) is not None


def list_tools() -> list[dict]:
    out = []
    for k, v in load_registry().items():
        out.append({"id": k, "title": v["title"], "group": v.get("group", ""), "description": v.get("description", ""),
                    "params": v.get("params", []), "available": installed(v),
                    "routes": v.get("routes") or (["none"] if v.get("network") == "none" else ["direct", "proxy", "tor"]),
                    "install": "akita tool install " + k if (v.get("source") or v.get("pypi")) else (v.get("requires") or {}).get("install"),
                    "secrets": [s["name"] for s in v.get("secrets", [])], "secret_group": v.get("secret_group"),
                    "source": v.get("source") or ({"repo": "pypi:" + v["pypi"]["package"], "commit": v["pypi"]["version"]} if v.get("pypi") else None),
                    "license": v.get("license"), "homepage": v.get("homepage"), "user": v.get("user", False)})
    return out


# ------------------------------------------------------------------ instalacja
def _run(cmd: list[str], cwd: Path | None = None, log=None) -> None:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if log:
        log(f"$ {' '.join(cmd)}\n{p.stdout[-4000:]}{p.stderr[-4000:]}")
    if p.returncode:
        raise AkitaError(f"Polecenie nie powiodĹ‚o siÄ™ ({p.returncode}): {' '.join(cmd)}\n{p.stderr[-2000:]}")


def install_tool(tool: str, log=print) -> dict:
    t = get_tool(tool)
    s = t.get("source")
    if not s and t.get("pypi"):
        return _install_pypi(tool, t, log)
    if not s:
        req = (t.get("requires") or {}).get("install")
        if req and not installed(t):
            _run([sys.executable, "-m", "pip", "install", req.split()[-1]], log=log)
        return {"tool": tool, "installed": installed(t)}
    d = src_dir(t)
    if (d / ".akita-ok").exists():
        return {"tool": tool, "installed": True, "path": str(d), "commit": s["commit"], "already": True}
    if not shutil.which("git"):
        raise AkitaError("Brak git w PATH (https://git-scm.com/download/win)")
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    d.parent.mkdir(parents=True, exist_ok=True)
    _run(["git", "clone", "--quiet", s["repo"], str(d)], log=log)
    _run(["git", "-c", "advice.detachedHead=false", "checkout", "--quiet", s["commit"]], cwd=d, log=log)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
    if head != s["commit"]:
        raise AkitaError(f"Commit niezgodny: {head} != {s['commit']}")
    _run([sys.executable, "-m", "venv", str(d / ".venv")], log=log)
    vp = str(venv_python(t))
    _run([vp, "-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"], log=log)
    if s.get("requirements"):
        _run([vp, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", str(d / s["requirements"])], log=log)
    # PySocks: obsĹ‚uga tras socks5h (Tor) w requests przez ALL_PROXY/HTTPS_PROXY
    _run([vp, "-m", "pip", "install", "--disable-pip-version-check", "-q", "pysocks"], log=log)
    (d / ".akita-ok").write_text(json.dumps({"commit": head, "installed": now()}), encoding="utf-8")
    return {"tool": tool, "installed": True, "path": str(d), "commit": head}


def _install_pypi(tool: str, t: dict, log=print) -> dict:
    pp = t["pypi"]
    d = src_dir(t)
    if (d / ".akita-ok").exists():
        return {"tool": tool, "installed": True, "path": str(d), "version": pp["version"], "already": True}
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    _run([sys.executable, "-m", "venv", "--clear", str(d / ".venv")], log=log)
    vp = str(venv_python(t))
    _run([vp, "-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"], log=log)
    ex = pp.get("extras") or []
    ex = [x.strip() for x in ex.split(",")] if isinstance(ex, str) else list(ex)
    spec = f"{pp['package']}{('[' + ','.join(ex) + ']') if ex else ''}=={pp['version']}"
    _run([vp, "-m", "pip", "install", "--disable-pip-version-check", "-q", spec, *pp.get("with", []), "pysocks"], log=log)
    ver = subprocess.run([vp, "-m", "pip", "show", pp["package"]], capture_output=True, text=True).stdout
    got = next((l.split(":", 1)[1].strip() for l in ver.splitlines() if l.startswith("Version:")), "")
    if got != pp["version"]:
        raise AkitaError(f"Wersja niezgodna: {got} != {pp['version']}")
    (d / ".akita-ok").write_text(json.dumps({"package": pp["package"], "version": got, "installed": now()}), encoding="utf-8")
    return {"tool": tool, "installed": True, "path": str(d), "version": got}


def install_in_background(tool: str) -> dict:
    get_tool(tool)
    logf = home() / "narzedzia" / f"_instalacja-{tool}.log"
    logf.parent.mkdir(parents=True, exist_ok=True)
    fh = open(logf, "wb")
    flags = (0x00000008 | 0x00000200 | 0x08000000) if os.name == "nt" else 0
    subprocess.Popen([sys.executable, "-m", "akita.cli", "tool", "install", tool], stdout=fh, stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL, creationflags=flags, start_new_session=os.name != "nt", close_fds=True)
    return {"tool": tool, "started": True, "log": str(logf)}


# ------------------------------------------------------------------ parametry
def _split(v: str) -> list[str]:
    return [x for x in re.split(r"[\s,;]+", v.strip()) if x]


def _lines(v: str) -> list[str]:
    return [x.strip() for x in re.split(r"[\r\n,;]+", v) if x.strip() and not x.strip().startswith("#")]


def jobs_dir() -> Path:
    d = home() / "zadania"
    d.mkdir(parents=True, exist_ok=True)
    return d


def prepare(eng: Engine, tool: str, values: dict, case: str | None = None, route: str | None = None) -> dict:
    """Waliduje parametry, tworzy folder przebiegu, buduje argv. Zwraca opis przebiegu (bez uruchamiania)."""
    t = get_tool(tool)
    if not installed(t):
        hint = "akita tool install " + tool if (t.get("source") or t.get("pypi")) else (t.get("requires") or {}).get("install")
        raise AkitaError(f"NarzÄ™dzie {tool} nie jest zainstalowane. Zainstaluj: {hint}")
    case = case or eng.current_case()
    if not isinstance(values, dict):
        values = {"value": str(values)}
    params = t.get("params", [])
    if "value" in values and len(params) >= 1 and params[0]["name"] not in values:
        values = {**values, params[0]["name"]: values.pop("value")}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    job_id = f"{stamp}-{tool}-{uuid.uuid4().hex[:6]}"
    out = home() / "przebiegi" / case / job_id
    inp = out / "_wejscie"
    out.mkdir(parents=True)
    resolved: dict[str, object] = {}
    shown: dict[str, object] = {}
    watch: list[str] = []
    for p in params:
        n, kind = p["name"], p.get("kind", "value")
        raw = values.get(n, p.get("default", ""))
        raw = "" if raw is None else raw
        if kind == "flag":
            resolved[n] = shown[n] = str(raw).strip().lower() in TRUE
            continue
        if kind == "file":
            if not raw:
                if p.get("required"):
                    raise AkitaError(f"Wymagany plik: {p.get('label', n)}")
                resolved[n] = ""
                continue
            items = raw if isinstance(raw, list) else [raw]
            dst = inp / n
            dst.mkdir(parents=True, exist_ok=True)
            names = []
            for it in items:
                if isinstance(it, dict):
                    f = dst / safe_filename(it.get("name") or "plik")
                    f.write_bytes(base64.b64decode(it["data_b64"]))
                else:
                    srcf = Path(str(it)).expanduser()
                    if not srcf.is_file():
                        raise AkitaError(f"Nie ma pliku: {srcf}")
                    f = dst / safe_filename(srcf.name)
                    shutil.copy2(srcf, f)
                ext = p.get("ext")
                if ext and f.suffix.lower() not in ext:
                    raise AkitaError(f"{p.get('label', n)}: dozwolone rozszerzenia {ext}")
                names.append(f.name)
            resolved[n] = str(dst / names[0])
            resolved[n + ".dir"] = str(dst)
            shown[n] = names
            continue
        if kind == "run":
            if not raw:
                if p.get("required"):
                    raise AkitaError(f"Wymagany wczeĹ›niejszy przebieg: {p.get('label', n)}")
                resolved[n] = ""
                continue
            j = job_status(str(raw), tail=0)
            if j["case"] != case or (p.get("of") and j["tool"] not in p["of"]):
                raise AkitaError(f"Przebieg {raw} nie pasuje (sprawa/narzÄ™dzie)")
            resolved[n] = j["out"]
            watch.append(j["out"])
            shown[n] = str(raw)
            continue
        sval = str(raw).strip()
        if not sval:
            if p.get("required"):
                raise AkitaError(f"Wymagany parametr: {p.get('label', n)}")
            resolved[n] = ""
            continue
        if kind in ("list", "lines"):
            items = _split(sval) if kind == "list" else _lines(sval)
            for it in items:
                if not re.fullmatch(p["pattern"], it):
                    raise AkitaError(f"Niepoprawna wartoĹ›Ä‡ w {p.get('label', n)}: {it!r}")
            if p.get("max_items") and len(items) > p["max_items"]:
                raise AkitaError(f"{p.get('label', n)}: maks. {p['max_items']} pozycji")
            shown[n] = items
            if kind == "lines":
                inp.mkdir(parents=True, exist_ok=True)
                f = inp / f"{n}.txt"
                f.write_text("\n".join(items) + "\n", encoding="utf-8")
                resolved[n] = str(f)
            else:
                resolved[n] = items
            continue
        if "choices" in p:
            if sval not in p["choices"]:
                raise AkitaError(f"{p.get('label', n)}: dozwolone {p['choices']}")
        elif not re.fullmatch(p["pattern"], sval):
            raise AkitaError(f"Niepoprawna wartoĹ›Ä‡ dla {p.get('label', n)}: {sval!r}")
        resolved[n] = shown[n] = sval

    state = home() / "narzedzia" / "_stan" / (t.get("secret_group") or tool)
    state.mkdir(parents=True, exist_ok=True)
    base = {"python": sys.executable, "venv_python": str(venv_python(t) or sys.executable), "venv_bin": str(Path(str(venv_python(t) or sys.executable)).parent),
            "src": str(src_dir(t) or ""), "out": str(out), "state": str(state), "case": case}

    def sub(s: str):
        m = PH.fullmatch(s)
        if m and m.group(1) in resolved and isinstance(resolved[m.group(1)], list):
            return list(resolved[m.group(1)])
        def rep(mm):
            key = mm.group(1) + (".dir" if mm.group(2) else "")
            if key in base:
                return base[key]
            if key in resolved:
                v = resolved[key]
                return " ".join(v) if isinstance(v, list) else ("" if v is True or v is False else str(v))
            raise AkitaError(f"Nieznany symbol w argv: {mm.group(0)}")
        return [PH.sub(rep, s)]

    argv: list[str] = []
    for a in t["argv"]:
        if isinstance(a, dict):
            v = resolved.get(a["if"])
            if v in ("", None, False, []):
                continue
            for x in a["args"]:
                argv += sub(x)
        else:
            argv += sub(a)
    job = {"id": job_id, "tool": tool, "title": t["title"], "case": case, "params": shown, "argv": argv,
           "cwd": str(state if t.get("source") else out), "out": str(out), "watch": watch,
           "timeout": t.get("timeout", 600), "stdout_file": t.get("stdout_file", "_przebieg.log"),
           "secret_group": t.get("secret_group") or tool, "secrets": t.get("secrets", []),
           "tool_version": (t.get("source") or {}).get("commit") or t.get("version") or "builtin",
           "network": t.get("network", "direct"), "route": route, "limits": t.get("limits", {}),
           "ok_exit": t.get("ok_exit", [0]), "status": "prepared", "created": now()}
    allowed = t.get("routes") or (["none"] if job["network"] == "none" else ["direct", "proxy", "tor"])
    job["route"] = route or allowed[0]
    if job["route"] not in allowed:
        shutil.rmtree(out, ignore_errors=True)
        raise AkitaError(f"{tool}: trasa {job['route']} niedozwolona (dozwolone: {', '.join(allowed)})")
    from .net import resolve
    try:
        resolve(job["route"])
    except AkitaError:
        shutil.rmtree(out, ignore_errors=True)
        raise
    for s in job["secrets"]:
        if s.get("required"):
            from .secrets import get_secret
            if not get_secret(job["secret_group"], s["name"]):
                shutil.rmtree(out, ignore_errors=True)
                raise AkitaError(f"Brak sekretu {s['name']} (grupa {job['secret_group']}). "
                                 f"Ustaw: akita secret set {job['secret_group']} {s['name']}")
    _save_job(job)
    return job


def _save_job(job: dict) -> None:
    f = jobs_dir() / f"{job['id']}.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, f)


def _kill_tree(pid: int) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.killpg(pid, 9)
        except OSError:
            pass


# ------------------------------------------------------------------ wykonanie
def execute(eng: Engine, job: dict, stream=None) -> dict:
    from .secrets import get_secret
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
           "AKITA_RUN_DIR": job["out"]}
    for s in job["secrets"]:
        v = get_secret(job["secret_group"], s["name"])
        if v:
            env[s["name"]] = v
    out = Path(job["out"])
    log_f = out / job["stdout_file"]
    err_f = out / "_bledy.log"
    started_ts = time.time()
    job.update(status="running", started=now(), worker_pid=os.getpid())
    _save_job(job)
    import threading
    from .net import env_for
    from .sandbox import JobSandbox
    env.update(env_for(job.get("route") or "direct"))
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    t0 = time.monotonic()
    timed_out = False
    lim = job.get("limits") or {}
    with open(log_f, "wb") as fo, open(err_f, "wb") as fe, \
            JobSandbox(lim.get("memory_mb", 4096), lim.get("max_processes", 64)) as box:
        p = subprocess.Popen(job["argv"], cwd=job["cwd"], stdout=subprocess.PIPE if stream else fo, stderr=fe,
                             stdin=subprocess.DEVNULL, env=env, **kw)
        job["pid"] = p.pid
        job["sandbox"] = {"job_object": box.assign(p.pid), **box.limits}
        _save_job(job)

        def on_timeout():
            nonlocal timed_out
            timed_out = True
            box.terminate()
            _kill_tree(p.pid)
        timer = threading.Timer(job["timeout"], on_timeout) if job["timeout"] else None
        if timer:
            timer.daemon = True
            timer.start()
        try:
            if stream:
                for line in iter(p.stdout.readline, b""):
                    fo.write(line)
                    stream(line.decode("utf-8", "replace"))
            p.wait()
        finally:
            if timer:
                timer.cancel()
            job["sandbox"]["peak_memory_mb"] = box.peak_memory_mb()
            box.terminate()  # sprzÄ…tanie procesĂłw potomnych, ktĂłre przeĹĽyĹ‚y proces gĹ‚Ăłwny
    seconds = round(time.monotonic() - t0, 2)
    cur = json.loads((jobs_dir() / f"{job['id']}.json").read_text(encoding="utf-8"))
    cancelled = cur.get("status") == "cancelling"
    if err_f.stat().st_size == 0:
        err_f.unlink()
    # dowody: wszystko w folderze przebiegu + pliki zmienione w obserwowanych folderach
    files = sorted(f for f in out.rglob("*") if f.is_file())
    for w in job.get("watch", []):
        files += sorted(f for f in Path(w).rglob("*") if f.is_file() and f.stat().st_mtime >= started_ts - 1
                        and Path(w) != out)
    evidence = []
    for f in files:
        ev = eng.add_evidence(f, f"runner:{job['tool']}:{job['id']}", job["case"])
        evidence.append({"file": f.relative_to(out).as_posix() if out in f.parents else str(f),
                         "sha256": ev["sha256"], "size": f.stat().st_size})
    manifest = {"job": job["id"], "tool": job["tool"], "tool_version": job["tool_version"], "params": job["params"],
                "argv": job["argv"][1:], "exit": p.returncode, "timeout": timed_out, "cancelled": cancelled,
                "seconds": seconds, "network": job["network"], "route": job.get("route"),
                "sandbox": job.get("sandbox"), "files": evidence}
    mf = out / "_manifest.json"
    mf.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    mev = eng.add_evidence(mf, f"runner:{job['tool']}:{job['id']}:manifest", job["case"])
    entry = eng.log("tool.run", {k: manifest[k] for k in ("job", "params", "argv", "exit", "timeout", "cancelled",
                                                          "seconds", "network", "route", "sandbox")} | {"files": len(evidence)},
                    case=job["case"], tool=job["tool"], tool_version=job["tool_version"], result_sha=mev["sha256"])
    status = "cancelled" if cancelled else ("timeout" if timed_out else ("done" if p.returncode in job.get("ok_exit", [0]) else "failed"))
    job.update(status=status, ended=now(), exit=p.returncode, seconds=seconds, files=len(evidence),
               manifest_sha=mev["sha256"], log_seq=entry["seq"])
    from .net import settings
    if settings().get("tsa_auto"):  # automatyczny znacznik RFC 3161 manifestu przebiegu
        try:
            from .tsa import stamp_digest
            job["stamp"] = stamp_digest(eng, mev["sha256"], "manifest", settings().get("tsa", "freetsa"), job["case"])
        except Exception as e:  # brak sieci nie moĹĽe psuÄ‡ przebiegu
            job["stamp"] = {"error": str(e)}
    _save_job(job)
    return job


def _tail(f: Path, n: int) -> str:
    if not n or not f.exists():
        return ""
    with open(f, "rb") as fh:
        fh.seek(0, 2)
        size = fh.tell()
        fh.seek(max(0, size - n))
        return fh.read().decode("utf-8", "replace").replace("\r\n", "\n")


def run_tool(eng: Engine, tool: str, values, case: str | None = None, stream=None,
             route: str | None = None) -> dict:
    """Uruchomienie synchroniczne (CLI, konsola, krĂłtkie narzÄ™dzia)."""
    job = execute(eng, prepare(eng, tool, values, case, route), stream=stream)
    out = Path(job["out"])
    job["stdout"] = _tail(out / job["stdout_file"], 200_000)
    job["stderr"] = _tail(out / "_bledy.log", 20_000)
    return job


def start_job(eng: Engine, tool: str, values, case: str | None = None, route: str | None = None) -> dict:
    """Uruchomienie w tle: osobny proces roboczy, niezaleĹĽny od przeglÄ…darki."""
    job = prepare(eng, tool, values, case, route)
    argv = [sys.executable, "-m", "akita.runner", job["id"]]
    env = {**os.environ}
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
        try:
            subprocess.Popen(argv, creationflags=flags | 0x01000000, close_fds=True, env=env,  # BREAKAWAY_FROM_JOB
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            subprocess.Popen(argv, creationflags=flags, close_fds=True, env=env,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(argv, start_new_session=True, close_fds=True, env=env,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    job["status"] = "queued"
    _save_job(job)
    return job


def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def job_status(job_id: str, tail: int = 8000) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", job_id):
        raise AkitaError("Niepoprawny identyfikator zadania")
    f = jobs_dir() / f"{job_id}.json"
    if not f.exists():
        raise AkitaError(f"Nie ma zadania {job_id}")
    job = json.loads(f.read_text(encoding="utf-8"))
    if job.get("status") in ("running", "cancelling") and not _alive(job.get("worker_pid")):
        job.update(status="failed", error="Proces roboczy zakoĹ„czyĹ‚ siÄ™ bez zapisu wyniku (np. zamkniÄ™cie systemu). "
                                          "Pliki z folderu przebiegu moĹĽna dodaÄ‡ rÄ™cznie: akita evidence add â€¦", ended=now())
        _save_job(job)
    elif job.get("status") == "queued" and time.time() - os.path.getmtime(f) > 120:
        job.update(status="failed", error="Proces roboczy nie wystartowaĹ‚", ended=now())
        _save_job(job)
    if tail:
        job["stdout"] = _tail(Path(job["out"]) / job["stdout_file"], tail)
        job["stderr"] = _tail(Path(job["out"]) / "_bledy.log", 4000)
    return job


def list_jobs(case: str | None = None, limit: int = 50) -> list[dict]:
    out = []
    for f in sorted(jobs_dir().glob("*.json"), reverse=True):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if case and j.get("case") != case:
            continue
        if j.get("status") in ("running", "cancelling", "queued"):
            j = job_status(j["id"], tail=0)
        out.append({k: j.get(k) for k in ("id", "tool", "title", "case", "status", "created", "ended", "exit",
                                          "files", "seconds", "params")})
        if len(out) >= limit:
            break
    return out


def cancel_job(job_id: str) -> dict:
    job = job_status(job_id, tail=0)
    if job["status"] not in ("running", "queued"):
        return job
    job["status"] = "cancelling"
    _save_job(job)
    if job.get("pid"):
        _kill_tree(job["pid"])
    return job


def _worker(job_id: str) -> int:
    job = job_status(job_id, tail=0)
    eng = Engine()
    try:
        execute(eng, job)
        return 0
    except Exception as e:  # zapisz bĹ‚Ä…d w zadaniu
        job.update(status="failed", error=f"{type(e).__name__}: {e}", ended=now())
        _save_job(job)
        return 1
    finally:
        eng.close()


if __name__ == "__main__":
    sys.exit(_worker(sys.argv[1]))
