"""AKITA engine core: paths, database, cases, LogVault, evidence, notes.

Standard library only (ADR-007). All times are UTC (ISO 8601 with the Z suffix).
"""
from __future__ import annotations

import getpass
import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import __version__

GENESIS = "0" * 64
SCHEMA_VERSION = 1


class AkitaError(Exception):
    """Error shown to the user (without a stack trace)."""


# ---------------------------------------------------------------- helpers

def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    t = t.encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:60] or "case"


def safe_filename(text: str) -> str:
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text).strip(" .")
    return (t or "note")[:120]


# ---------------------------------------------------------------- paths

# Data folder names used before 0.1-alpha.1 (Polish) → current English names. Migrated once on start.
LEGACY_NAMES = {"przebiegi": "runs", "tablica": "board", "notatki": "notes", "dowody": "evidence", "narzedzia": "tools",
                "zadania": "jobs", "narzedzia.json": "user_tools.json", "ustawienia.json": "settings.json",
                "sekrety.json": "secrets.json", "stan.json": "state.json", "obserwacje.json": "watches.json"}


def migrate_home(home: Path) -> None:
    """Rename legacy (Polish) data folders and files in AKITA_HOME to their English names."""
    if not home.is_dir():
        return
    for old, new in LEGACY_NAMES.items():
        src, dst = home / old, home / new
        if src.exists() and not dst.exists():
            try:
                src.rename(dst)
            except OSError:
                pass
    notes = home / "notes"
    if notes.is_dir():
        for case in notes.iterdir():
            j_old, j_new = case / "dziennik", case / "journal"
            if j_old.is_dir() and not j_new.exists():
                try:
                    j_old.rename(j_new)
                except OSError:
                    pass


_MIGRATED: set[str] = set()


@dataclass(frozen=True)
class Paths:
    home: Path

    @staticmethod
    def resolve() -> "Paths":
        env = os.environ.get("AKITA_HOME")
        if env:
            base = Path(env)
        elif os.name == "nt":
            base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AKITA"
        else:
            base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "akita"
        if str(base) not in _MIGRATED:
            _MIGRATED.add(str(base))
            migrate_home(base)
        return Paths(base)

    @property
    def db(self) -> Path:
        return self.home / "akita.db"

    @property
    def evidence(self) -> Path:
        return self.home / "evidence"

    @property
    def notes(self) -> Path:
        return Path(os.environ.get("AKITA_NOTES") or (self.home / "notes"))

    @property
    def state(self) -> Path:
        return self.home / "state.json"


# ---------------------------------------------------------------- database

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  created TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open'
);
CREATE TABLE IF NOT EXISTS log(
  seq INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,
  case_slug TEXT,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  tool TEXT NOT NULL,
  tool_version TEXT NOT NULL,
  params TEXT NOT NULL,
  result_sha TEXT,
  prev TEXT NOT NULL,
  hash TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS log_no_update BEFORE UPDATE ON log
  BEGIN SELECT RAISE(ABORT, 'LogVault: entries are append-only'); END;
CREATE TRIGGER IF NOT EXISTS log_no_delete BEFORE DELETE ON log
  BEGIN SELECT RAISE(ABORT, 'LogVault: entries are append-only'); END;
CREATE TABLE IF NOT EXISTS evidence(
  id INTEGER PRIMARY KEY,
  case_slug TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  size INTEGER NOT NULL,
  original_name TEXT NOT NULL,
  source TEXT,
  added TEXT NOT NULL,
  UNIQUE(case_slug, sha256)
);
"""


class Engine:
    def __init__(self, paths: Paths | None = None, actor: str | None = None):
        self.paths = paths or Paths.resolve()
        self.paths.home.mkdir(parents=True, exist_ok=True)
        self.actor = actor or getpass.getuser()
        self.db = sqlite3.connect(self.paths.db, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        self.db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    # ---------------------------------------------------------- state
    def _state(self) -> dict:
        try:
            return json.loads(self.paths.state.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_state(self, st: dict) -> None:
        self.paths.state.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    def current_case(self, required: bool = True) -> str | None:
        slug = self._state().get("current_case")
        if slug and self.get_case(slug):
            return slug
        if required:
            raise AkitaError("No active case. Use: akita case new \"title\" or akita case use <slug>")
        return None

    # ---------------------------------------------------------- LogVault
    def log(self, action: str, params: dict | None = None, *, case: str | None = None,
            tool: str = "akita-engine", tool_version: str = __version__,
            result_sha: str | None = None) -> dict:
        params = dict(params or {})
        if "stage" not in params and "etap" not in params:  # investigation stage (board.STAGES) for engine actions
            st = {"case.new": "plan", "evidence.add": "preservation", "stamp": "preservation",
                  "tool.run": "report" if tool == "report" else "collection"}.get(action)
            if st:
                params["stage"] = st
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")  # write lock: the chain stays consistent across processes
        row = self.db.execute("SELECT hash FROM log ORDER BY seq DESC LIMIT 1").fetchone()
        prev = row["hash"] if row else GENESIS
        entry = {"ts": now(), "case_slug": case, "actor": self.actor, "action": action,
                 "tool": tool, "tool_version": tool_version, "params": canonical(params),
                 "result_sha": result_sha, "prev": prev}
        entry["hash"] = sha256_bytes(canonical(entry).encode("utf-8"))
        cur = self.db.execute(
            "INSERT INTO log(ts,case_slug,actor,action,tool,tool_version,params,result_sha,prev,hash)"
            " VALUES(:ts,:case_slug,:actor,:action,:tool,:tool_version,:params,:result_sha,:prev,:hash)", entry)
        self.db.commit()
        entry["seq"] = cur.lastrowid
        return entry

    def log_entries(self, case: str | None = None, limit: int | None = None) -> list[dict]:
        q, a = "SELECT * FROM log", []
        if case:
            q += " WHERE case_slug=?"
            a.append(case)
        q += " ORDER BY seq"
        rows = [dict(r) for r in self.db.execute(q, a)]
        return rows[-limit:] if limit else rows

    def log_verify(self) -> dict:
        prev, problems, n = GENESIS, [], 0
        for r in self.db.execute("SELECT * FROM log ORDER BY seq"):
            n += 1
            e = {k: r[k] for k in ("ts", "case_slug", "actor", "action", "tool", "tool_version",
                                   "params", "result_sha", "prev")}
            if r["prev"] != prev:
                problems.append({"seq": r["seq"], "problem": "broken chain (entry removed or inserted)"})
            if sha256_bytes(canonical(e).encode("utf-8")) != r["hash"]:
                problems.append({"seq": r["seq"], "problem": "entry content changed"})
            prev = r["hash"]
        return {"ok": not problems, "entries": n, "head": prev, "problems": problems}

    # ---------------------------------------------------------- cases
    def get_case(self, slug: str) -> dict | None:
        r = self.db.execute("SELECT * FROM cases WHERE slug=?", (slug,)).fetchone()
        return dict(r) if r else None

    def list_cases(self) -> list[dict]:
        cur = self.current_case(required=False)
        out = []
        for r in self.db.execute("SELECT * FROM cases ORDER BY created"):
            d = dict(r)
            d["active"] = d["slug"] == cur
            out.append(d)
        return out

    def new_case(self, title: str) -> dict:
        title = title.strip()
        if not title:
            raise AkitaError("Case title must not be empty")
        base = slugify(title)
        slug, i = base, 2
        while self.get_case(slug):
            slug, i = f"{base}-{i}", i + 1
        self.db.execute("INSERT INTO cases(slug,title,created) VALUES(?,?,?)", (slug, title, now()))
        self.db.commit()
        self.log("case.new", {"title": title}, case=slug)
        self.use_case(slug)
        (self.paths.notes / slug).mkdir(parents=True, exist_ok=True)
        return self.get_case(slug)

    def use_case(self, slug: str) -> dict:
        c = self.get_case(slug)
        if not c:
            raise AkitaError(f"No such case: {slug}")
        st = self._state()
        st["current_case"] = slug
        self._save_state(st)
        return c

    # ---------------------------------------------------------- evidence
    def _blob(self, sha: str) -> Path:
        return self.paths.evidence / sha[:2] / sha

    def add_evidence(self, path: str | Path, source: str | None = None, case: str | None = None) -> dict:
        case = case or self.current_case()
        p = Path(path)
        if not p.is_file():
            raise AkitaError(f"No such file: {p}")
        sha = sha256_file(p)
        blob = self._blob(sha)
        if not blob.exists():
            blob.parent.mkdir(parents=True, exist_ok=True)
            tmp = blob.with_suffix(".tmp")
            shutil.copyfile(p, tmp)
            if sha256_file(tmp) != sha:
                tmp.unlink()
                raise AkitaError("The file changed while being copied")
            os.replace(tmp, blob)
            os.chmod(blob, stat.S_IREAD)
        exists = self.db.execute("SELECT 1 FROM evidence WHERE case_slug=? AND sha256=?", (case, sha)).fetchone()
        if not exists:
            self.db.execute("INSERT INTO evidence(case_slug,sha256,size,original_name,source,added) VALUES(?,?,?,?,?,?)",
                            (case, sha, p.stat().st_size, p.name, source, now()))
            self.db.commit()
            self.log("evidence.add", {"name": p.name, "size": p.stat().st_size, "source": source},
                     case=case, result_sha=sha)
        return {"sha256": sha, "name": p.name, "case": case, "duplicate": bool(exists), "path": str(blob)}

    def list_evidence(self, case: str | None = None) -> list[dict]:
        case = case or self.current_case()
        return [dict(r) for r in self.db.execute("SELECT * FROM evidence WHERE case_slug=? ORDER BY added", (case,))]

    def verify_evidence(self) -> dict:
        problems, n = [], 0
        for r in self.db.execute("SELECT DISTINCT sha256 FROM evidence"):
            n += 1
            blob = self._blob(r["sha256"])
            if not blob.exists():
                problems.append({"sha256": r["sha256"], "problem": "file missing"})
            elif sha256_file(blob) != r["sha256"]:
                problems.append({"sha256": r["sha256"], "problem": "content changed"})
        return {"ok": not problems, "files": n, "problems": problems}

    # ---------------------------------------------------------- notes
    def _notes_dir(self, case: str) -> Path:
        d = (self.paths.notes / case).resolve()
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _write_note(self, case: str, rel: str, text: str, action: str) -> dict:
        base = self._notes_dir(case)
        target = (base / rel).resolve()
        if base not in target.parents:
            raise AkitaError("Note path is outside the case folder")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        sha = sha256_file(target)
        self.log(action, {"file": target.relative_to(base).as_posix()}, case=case, result_sha=sha)
        return {"file": str(target), "sha256": sha}

    def journal(self, text: str, case: str | None = None) -> dict:
        case = case or self.current_case()
        ts = datetime.now(timezone.utc)
        rel = f"journal/{ts:%Y-%m-%d}.md"
        f = self._notes_dir(case) / rel
        head = "" if f.exists() else (f"---\ntype: journal\ncase: {case}\ndate: {ts:%Y-%m-%d}\n---\n\n"
                                       f"# Journal {ts:%Y-%m-%d}\n\n")
        old = f.read_text(encoding="utf-8") if f.exists() else ""
        return self._write_note(case, rel, old + head + f"- {ts:%H:%M:%S} UTC — {text.strip()}\n", "note.journal")

    def new_note(self, title: str, body: str = "", case: str | None = None, kind: str = "note") -> dict:
        case = case or self.current_case()
        rel = f"{safe_filename(title)}.md"
        if (self._notes_dir(case) / rel).exists():
            raise AkitaError(f"Note already exists: {rel}")
        fm = f"---\ntype: {kind}\ncase: {case}\ncreated: {now()}\ntags: []\n---\n\n# {title}\n\n{body}\n"
        return self._write_note(case, rel, fm, "note.new")

    def list_notes(self, case: str | None = None) -> list[dict]:
        case = case or self.current_case()
        base = self._notes_dir(case)
        return [{"file": p.relative_to(base).as_posix(), "size": p.stat().st_size}
                for p in sorted(base.rglob("*.md"))]
