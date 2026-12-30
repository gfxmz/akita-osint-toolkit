"""Rdzeń silnika AKITA: ścieżki, baza, sprawy, LogVault, dowody, notatki.

Tylko biblioteka standardowa (ADR-007). Wszystkie czasy w UTC (ISO 8601, sufiks Z).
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
    """Błąd zgłaszany użytkownikowi (bez śladu stosu)."""


# ---------------------------------------------------------------- narzędzia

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
    return t[:60] or "sprawa"


def safe_filename(text: str) -> str:
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text).strip(" .")
    return (t or "notatka")[:120]


# ---------------------------------------------------------------- ścieżki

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
        return Paths(base)

    @property
    def db(self) -> Path:
        return self.home / "akita.db"

    @property
    def evidence(self) -> Path:
        return self.home / "dowody"

    @property
    def notes(self) -> Path:
        return Path(os.environ.get("AKITA_NOTES") or (self.home / "notatki"))

    @property
    def state(self) -> Path:
        return self.home / "stan.json"


# ---------------------------------------------------------------- baza

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases(
  id INTEGER PRIMARY KEY,
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  created TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'otwarta'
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
  BEGIN SELECT RAISE(ABORT, 'LogVault: wpisy sa tylko do dopisywania'); END;
CREATE TRIGGER IF NOT EXISTS log_no_delete BEFORE DELETE ON log
  BEGIN SELECT RAISE(ABORT, 'LogVault: wpisy sa tylko do dopisywania'); END;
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

    # ---------------------------------------------------------- stan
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
            raise AkitaError("Brak aktywnej sprawy. Użyj: akita case new \"tytuł\" albo akita case use <slug>")
        return None

    # ---------------------------------------------------------- LogVault
    def log(self, action: str, params: dict | None = None, *, case: str | None = None,
            tool: str = "akita-engine", tool_version: str = __version__,
            result_sha: str | None = None) -> dict:
        params = dict(params or {})
        if "etap" not in params:  # faza procesu dochodzenia (board.STAGES) dla czynności silnika
            st = {"case.new": "plan", "evidence.add": "zabezpieczenie", "stamp": "zabezpieczenie",
                  "tool.run": "raport" if tool == "report" else "zbieranie"}.get(action)
            if st:
                params["etap"] = st
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")  # blokada zapisu: łańcuch spójny przy wielu procesach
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
                problems.append({"seq": r["seq"], "problem": "zerwany łańcuch (usunięty lub wstawiony wpis)"})
            if sha256_bytes(canonical(e).encode("utf-8")) != r["hash"]:
                problems.append({"seq": r["seq"], "problem": "zmieniona treść wpisu"})
            prev = r["hash"]
        return {"ok": not problems, "entries": n, "head": prev, "problems": problems}

    # ---------------------------------------------------------- sprawy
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
            raise AkitaError("Tytuł sprawy nie może być pusty")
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
            raise AkitaError(f"Nie ma sprawy: {slug}")
        st = self._state()
        st["current_case"] = slug
        self._save_state(st)
        return c

    # ---------------------------------------------------------- dowody
    def _blob(self, sha: str) -> Path:
        return self.paths.evidence / sha[:2] / sha

    def add_evidence(self, path: str | Path, source: str | None = None, case: str | None = None) -> dict:
        case = case or self.current_case()
        p = Path(path)
        if not p.is_file():
            raise AkitaError(f"Nie ma pliku: {p}")
        sha = sha256_file(p)
        blob = self._blob(sha)
        if not blob.exists():
            blob.parent.mkdir(parents=True, exist_ok=True)
            tmp = blob.with_suffix(".tmp")
            shutil.copyfile(p, tmp)
            if sha256_file(tmp) != sha:
                tmp.unlink()
                raise AkitaError("Plik zmienił się w trakcie kopiowania")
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
                problems.append({"sha256": r["sha256"], "problem": "brak pliku"})
            elif sha256_file(blob) != r["sha256"]:
                problems.append({"sha256": r["sha256"], "problem": "zmieniona zawartość"})
        return {"ok": not problems, "files": n, "problems": problems}

    # ---------------------------------------------------------- notatki
    def _notes_dir(self, case: str) -> Path:
        d = (self.paths.notes / case).resolve()
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _write_note(self, case: str, rel: str, text: str, action: str) -> dict:
        base = self._notes_dir(case)
        target = (base / rel).resolve()
        if base not in target.parents:
            raise AkitaError("Ścieżka notatki poza folderem sprawy")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        sha = sha256_file(target)
        self.log(action, {"file": target.relative_to(base).as_posix()}, case=case, result_sha=sha)
        return {"file": str(target), "sha256": sha}

    def journal(self, text: str, case: str | None = None) -> dict:
        case = case or self.current_case()
        ts = datetime.now(timezone.utc)
        rel = f"dziennik/{ts:%Y-%m-%d}.md"
        f = self._notes_dir(case) / rel
        head = "" if f.exists() else (f"---\ntyp: dziennik\nsprawa: {case}\ndata: {ts:%Y-%m-%d}\n---\n\n"
                                       f"# Dziennik {ts:%Y-%m-%d}\n\n")
        old = f.read_text(encoding="utf-8") if f.exists() else ""
        return self._write_note(case, rel, old + head + f"- {ts:%H:%M:%S} UTC — {text.strip()}\n", "note.journal")

    def new_note(self, title: str, body: str = "", case: str | None = None, kind: str = "notatka") -> dict:
        case = case or self.current_case()
        rel = f"{safe_filename(title)}.md"
        if (self._notes_dir(case) / rel).exists():
            raise AkitaError(f"Notatka już istnieje: {rel}")
        fm = f"---\ntyp: {kind}\nsprawa: {case}\nutworzono: {now()}\ntagi: []\n---\n\n# {title}\n\n{body}\n"
        return self._write_note(case, rel, fm, "note.new")

    def list_notes(self, case: str | None = None) -> list[dict]:
        case = case or self.current_case()
        base = self._notes_dir(case)
        return [{"file": p.relative_to(base).as_posix(), "size": p.stat().st_size}
                for p in sorted(base.rglob("*.md"))]
