"""Case board and investigation process (Berkeley Protocol + intelligence cycle).

Shared model for the HUB, the CLI and the TUI. Case state: <AKITA_HOME>/board/<case>.json.
Every change is written to LogVault with the process stage (field "stage"), so the log
documents the investigation phase by phase (Berkeley Protocol, §140).

Stages:
  0 plan          – research questions, scope, hypotheses, limits
  1 recon         – searching and monitoring
  2 triage        – preliminary assessment: collect or not (data minimisation)
  3 collection    – screenshots, HTML, tool results
  4 preservation  – SHA-256, LogVault, RFC 3161 timestamps
  5 verification  – source, file, content (Admiralty code A–F / 1–6)
  6 analysis      – graph, map, timeline, hypotheses, gaps
  7 report        – conclusions referencing evidence
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .core import AkitaError, Engine, now, slugify

STAGES = [
    ("plan", "Plan"), ("recon", "Reconnaissance"), ("triage", "Triage"), ("collection", "Collection"),
    ("preservation", "Preservation"), ("verification", "Verification"), ("analysis", "Analysis"), ("report", "Report"),
]
STAGE_IDS = [s for s, _ in STAGES]
COLUMNS = {"todo": "To do", "doing": "In progress", "done": "Established"}
SOURCE_GRADES = {
    "A": "completely reliable", "B": "usually reliable", "C": "fairly reliable",
    "D": "not usually reliable", "E": "unreliable", "F": "reliability cannot be judged",
}
INFO_GRADES = {
    "1": "confirmed by other sources", "2": "probably true", "3": "possibly true",
    "4": "doubtful", "5": "improbable", "6": "truth cannot be judged",
}
VERDICTS = ("in progress", "verified", "rejected")
HYPOTHESIS_STATUS = ("open", "confirmed", "refuted")
PIN_KINDS = ("note", "evidence", "url", "person", "account", "domain", "ip", "place", "result", "text")

# Values stored by versions before 0.1-alpha.1 (Polish) → current identifiers.
LEGACY = {
    "rozpoznanie": "recon", "ocena": "triage", "zbieranie": "collection", "zabezpieczenie": "preservation",
    "weryfikacja": "verification", "analiza": "analysis", "raport": "report",
    "w toku": "in progress", "zweryfikowany": "verified", "odrzucony": "rejected",
    "otwarta": "open", "potwierdzona": "confirmed", "obalona": "refuted",
    "do oceny": "pending", "zbierz": "collect", "odrzucone": "rejected",
    "notatka": "note", "dowod": "evidence", "osoba": "person", "konto": "account", "domena": "domain",
    "miejsce": "place", "wynik": "result", "tekst": "text",
}


def migrate_board(d: dict) -> dict:
    """Upgrade a board saved by an older (Polish) version in place."""
    pl = d.get("plan") or {}
    for old, new in (("pytania", "questions"), ("zakres", "scope"), ("hipotezy", "hypotheses"), ("ograniczenia", "limits")):
        if old in pl:
            pl.setdefault(new, pl.pop(old))
    for h in pl.get("hypotheses") or []:
        if "tekst" in h:
            h.setdefault("text", h.pop("tekst"))
        h["status"] = LEGACY.get(h.get("status"), h.get("status"))
    d["plan"] = pl
    for t in d.get("tasks") or []:
        t["stage"] = LEGACY.get(t.get("stage"), t.get("stage"))
    for p in d.get("pins") or []:
        p["kind"] = LEGACY.get(p.get("kind"), p.get("kind"))
    for x in d.get("triage") or []:
        x["status"] = LEGACY.get(x.get("status"), x.get("status"))
    for c in (d.get("verify") or {}).values():
        c["verdict"] = LEGACY.get(c.get("verdict"), c.get("verdict"))
    if d.get("format") == "akita-tablica/1":
        d["format"] = "akita-board/1"
    return d


def _id(prefix: str) -> str:
    return f"{prefix}-{os.urandom(3).hex()}"


def stage_id(v) -> str:
    """Accepts a number (0–7), an identifier or a stage name (current or legacy)."""
    s = str(v).strip().lower()
    s = LEGACY.get(s, s)
    if s.isdigit() and int(s) < len(STAGES):
        return STAGE_IDS[int(s)]
    for sid, name in STAGES:
        if s in (sid, name.lower()):
            return sid
    raise AkitaError(f"Unknown stage: {v!r} (allowed 0–7 or {', '.join(STAGE_IDS)})")


def empty_board() -> dict:
    return {"format": "akita-board/1", "plan": {"questions": [], "scope": "", "hypotheses": [], "limits": ""},
            "tasks": [], "pins": [], "triage": [], "verify": {}}


class Board:
    def __init__(self, eng: Engine, case: str | None = None):
        self.eng = eng
        self.case = case or eng.current_case()
        if not eng.get_case(self.case):
            raise AkitaError(f"No such case: {self.case}")
        self.path = eng.paths.home / "board" / f"{self.case}.json"

    # ------------------------------------------------------------ storage
    def load(self) -> dict:
        if not self.path.exists():
            return empty_board()
        d = migrate_board(json.loads(self.path.read_text(encoding="utf-8")))
        base = empty_board()
        base.update(d)
        for k, v in empty_board()["plan"].items():
            base["plan"].setdefault(k, v)
        return base

    def _save(self, d: dict, action: str, params: dict, stage: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
        self.eng.log(action, {**params, "stage": stage}, case=self.case)

    # ------------------------------------------------------------ plan (stage 0)
    def plan_set(self, questions: list[str] | None = None, scope: str | None = None,
                 limits: str | None = None, hypothesis: str | None = None) -> dict:
        d = self.load()
        pl = d["plan"]
        if questions is not None:
            pl["questions"] = [q.strip() for q in questions if q.strip()]
        if scope is not None:
            pl["scope"] = scope.strip()
        if limits is not None:
            pl["limits"] = limits.strip()
        if hypothesis:
            pl["hypotheses"].append({"id": _id("h"), "text": hypothesis.strip(), "status": "open", "created": now()})
        self._save(d, "plan.set", {"questions": len(pl["questions"]), "hypotheses": len(pl["hypotheses"])}, "plan")
        return pl

    def hypothesis_set(self, hid: str, status: str) -> dict:
        status = LEGACY.get(status, status)
        if status not in HYPOTHESIS_STATUS:
            raise AkitaError("Hypothesis status: " + " | ".join(HYPOTHESIS_STATUS))
        d = self.load()
        h = next((x for x in d["plan"]["hypotheses"] if x["id"] == hid or x["id"].endswith(hid)), None)
        if not h:
            raise AkitaError(f"No hypothesis {hid}")
        h["status"], h["updated"] = status, now()
        self._save(d, "plan.hypothesis", {"id": h["id"], "status": status}, "analysis")
        return h

    # ------------------------------------------------------------ tasks
    def task_add(self, title: str, stage="recon", tool: str | None = None, input: dict | None = None,
                 column: str = "todo", note: str = "") -> dict:
        if not title.strip():
            raise AkitaError("A task needs a title")
        if column not in COLUMNS:
            raise AkitaError(f"Column: {', '.join(COLUMNS)}")
        d = self.load()
        t = {"id": _id("t"), "title": title.strip(), "stage": stage_id(stage), "column": column,
             "tool": tool or None, "input": input or {}, "job": None, "note": note, "result": "",
             "created": now(), "updated": now()}
        d["tasks"].append(t)
        self._save(d, "task.add", {"id": t["id"], "title": t["title"], "tool": tool}, t["stage"])
        return t

    def _task(self, d: dict, tid: str) -> dict:
        t = next((x for x in d["tasks"] if x["id"] == tid or x["id"].endswith(tid)), None)
        if not t:
            raise AkitaError(f"No task {tid}")
        return t

    def task_update(self, tid: str, **ch) -> dict:
        d = self.load()
        t = self._task(d, tid)
        if "column" in ch and ch["column"] is not None and ch["column"] not in COLUMNS:
            raise AkitaError(f"Column: {', '.join(COLUMNS)}")
        if ch.get("stage") is not None:
            ch["stage"] = stage_id(ch["stage"])
        for k in ("title", "column", "stage", "note", "result", "job", "tool", "input"):
            if ch.get(k) is not None:
                t[k] = ch[k]
        t["updated"] = now()
        self._save(d, "task.update", {"id": t["id"], **{k: v for k, v in ch.items() if k in ("column", "stage", "job") and v}},
                   t["stage"])
        return t

    def task_delete(self, tid: str) -> dict:
        d = self.load()
        t = self._task(d, tid)
        d["tasks"].remove(t)
        self._save(d, "task.delete", {"id": t["id"], "title": t["title"]}, t["stage"])
        return {"deleted": t["id"]}

    def task_run(self, tid: str, route: str | None = None) -> dict:
        """Runs the task's tool in the background; the task moves to "In progress"."""
        from . import runner
        d = self.load()
        t = self._task(d, tid)
        if not t.get("tool"):
            raise AkitaError("The task has no tool assigned")
        job = runner.start_job(self.eng, t["tool"], t.get("input") or {}, case=self.case, route=route)
        return self.task_update(t["id"], column="doing", job=job["id"])

    def sync_jobs(self) -> int:
        """Tasks "In progress" whose run finished move to "Established" (or back to "To do" on failure)."""
        from . import runner
        d = self.load()
        changed = 0
        for t in d["tasks"]:
            if t["column"] != "doing" or not t.get("job"):
                continue
            try:
                st = runner.job_status(t["job"], tail=0)
            except AkitaError:
                continue
            if st.get("status") in ("done", "failed", "timeout", "cancelled"):
                ok = st["status"] == "done"
                t["column"] = "done" if ok else "todo"
                t["result"] = f"{st['status']}, files: {st.get('files', 0)}"
                t["updated"] = now()
                changed += 1
        if changed:
            self._save(d, "task.sync", {"changed": changed}, "collection")
        return changed

    # ------------------------------------------------------------ pins
    def pin_add(self, kind: str, label: str, ref: str = "") -> dict:
        kind = LEGACY.get(kind, kind)
        if kind not in PIN_KINDS:
            raise AkitaError(f"Kind: {', '.join(PIN_KINDS)}")
        d = self.load()
        p = {"id": _id("p"), "kind": kind, "label": label.strip()[:300], "ref": ref.strip()[:2000], "created": now()}
        d["pins"].append(p)
        self._save(d, "pin.add", {"id": p["id"], "kind": kind, "label": p["label"]}, "analysis")
        return p

    def pin_delete(self, pid: str) -> dict:
        d = self.load()
        p = next((x for x in d["pins"] if x["id"] == pid or x["id"].endswith(pid)), None)
        if not p:
            raise AkitaError(f"No pinned item {pid}")
        d["pins"].remove(p)
        self._save(d, "pin.delete", {"id": p["id"]}, "analysis")
        return {"deleted": p["id"]}

    # ------------------------------------------------------------ triage (stage 2)
    def triage_add(self, ref: str, label: str = "", source: str = "") -> dict:
        d = self.load()
        it = {"id": _id("r"), "ref": ref.strip()[:2000], "label": (label or ref).strip()[:300], "source": source,
              "status": "pending", "reason": "", "created": now(), "decided": None}
        d["triage"].append(it)
        self._save(d, "triage.add", {"id": it["id"], "ref": it["ref"]}, "recon")
        return it

    def triage_decide(self, iid: str, decision: str, reason: str) -> dict:
        decision = {"zbierz": "collect", "odrzuć": "reject", "odrzuc": "reject"}.get(decision, decision)
        if decision not in ("collect", "reject"):
            raise AkitaError("Decision: collect | reject")
        if not reason.strip():
            raise AkitaError("Triage requires a justification (relevance, proportionality, privacy)")
        d = self.load()
        it = next((x for x in d["triage"] if x["id"] == iid or x["id"].endswith(iid)), None)
        if not it:
            raise AkitaError(f"No item {iid}")
        it["status"] = "collect" if decision == "collect" else "rejected"
        it["reason"], it["decided"] = reason.strip(), now()
        self._save(d, "triage.decide", {"id": it["id"], "decision": it["status"], "reason": it["reason"]}, "triage")
        if it["status"] == "collect":
            self.task_add(f"Preserve: {it['label']}", "collection", note=it["ref"])
        return it

    # ------------------------------------------------------------ verification (stage 5)
    def verify_set(self, sha: str, source: str | None = None, info: str | None = None, file: str | None = None,
                   content: str | None = None, verdict: str | None = None, note: str | None = None) -> dict:
        ev = {e["sha256"]: e for e in self.eng.list_evidence(self.case)}
        full = next((s for s in ev if s == sha or s.startswith(sha)), None) if len(sha) >= 6 else None
        if not full:
            raise AkitaError(f"No evidence {sha} in case {self.case}")
        if source and source.upper() not in SOURCE_GRADES:
            raise AkitaError("Source grade: A–F")
        if info and str(info) not in INFO_GRADES:
            raise AkitaError("Information grade: 1–6")
        verdict = LEGACY.get(verdict, verdict) if verdict else verdict
        if verdict and verdict not in VERDICTS:
            raise AkitaError(f"Verdict: {' | '.join(VERDICTS)}")
        d = self.load()
        card = d["verify"].get(full) or {"source": "", "info": "", "file": "", "content": "", "verdict": "in progress", "note": ""}
        for k, v in (("source", source and source.upper()), ("info", info and str(info)), ("file", file),
                     ("content", content), ("verdict", verdict), ("note", note)):
            if v is not None:
                card[k] = v
        card["updated"] = now()
        card["name"] = ev[full].get("original_name", "")
        d["verify"][full] = card
        self._save(d, "verify.set", {"sha256": full, "grade": f"{card['source']}{card['info']}", "verdict": card["verdict"]},
                   "verification")
        return {"sha256": full, **card}

    # ------------------------------------------------------------ status
    def status(self) -> dict:
        from . import runner
        self.sync_jobs()
        d = self.load()
        ev = self.eng.list_evidence(self.case)
        ver = d["verify"]
        unverified = [e for e in ev if (ver.get(e["sha256"]) or {}).get("verdict") != "verified"]
        jobs = [j for j in runner.list_jobs(self.case, 50) if j.get("status") in ("running", "prepared")]
        cols = {c: sum(1 for t in d["tasks"] if t["column"] == c) for c in COLUMNS}
        per_stage = {s: sum(1 for t in d["tasks"] if t["stage"] == s and t["column"] != "done") for s in STAGE_IDS}
        counters = {
            "plan": len(d["plan"]["questions"]),
            "recon": per_stage["recon"],
            "triage": sum(1 for x in d["triage"] if x["status"] == "pending"),
            "collection": len(jobs) + per_stage["collection"],
            "preservation": len(ev),
            "verification": len(unverified),
            "analysis": sum(1 for h in d["plan"]["hypotheses"] if h["status"] == "open"),
            "report": len(self.eng.list_notes(self.case)),
        }
        warn = []
        if not d["plan"]["questions"]:
            warn.append("No research questions yet (stage 0 – Plan).")
        if counters["triage"]:
            warn.append(f"Awaiting triage: {counters['triage']}.")
        if unverified:
            warn.append(f"Evidence without positive verification: {len(unverified)} – keep it out of conclusions.")
        # current stage: the first one with a backlog, in process order
        order = ["plan", "triage", "collection", "verification", "analysis"]
        current = next((s for s in order if (s == "plan" and not counters["plan"]) or (s != "plan" and counters[s])),
                       "report" if ev else "recon")
        return {"case": self.case, "title": self.eng.get_case(self.case)["title"], "stage": current,
                "stages": [{"id": s, "name": n, "n": counters[s]} for s, n in STAGES],
                "columns": cols, "jobs": jobs, "warnings": warn, "pins": len(d["pins"]),
                "log": self.eng.log_entries(self.case, 8)}

    def full(self) -> dict:
        self.sync_jobs()
        d = self.load()
        return {**d, "status": self.status(), "stages": [{"id": s, "name": n} for s, n in STAGES], "columns": COLUMNS,
                "grades": {"source": SOURCE_GRADES, "info": INFO_GRADES}}


# ---------------------------------------------------------------- suggestions
TYPE_PATTERNS = [
    ("email", r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"),
    ("phone", r"^\+?[0-9][0-9 ()-]{6,18}$"),
    ("ip", r"^(\d{1,3}\.){3}\d{1,3}$|^[0-9a-fA-F:]{3,39}:[0-9a-fA-F]{0,4}$"),
    ("coords", r"^-?\d{1,2}\.\d+\s*,\s*-?\d{1,3}\.\d+$"),
    ("url", r"^https?://\S+$"),
    ("hash", r"^[0-9a-fA-F]{32}$|^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$"),
    ("domain", r"^(?=.{1,253}$)([A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}$"),
    ("nip", r"^\d{3}-?\d{3}-?\d{2}-?\d{2}$|^\d{10}$"),
    ("login", r"^@?[A-Za-z0-9._-]{2,64}$"),
]
TYPE_TOOLS = {
    "email": ["holehe", "socialscan", "mailscope", "permutator"],
    "phone": ["phonescope", "ignorant", "tg-phone"],
    "ip": ["ipscope", "rdap", "traceroute"],
    "coords": ["geoconvert", "geoquery", "gnomon", "eter"],
    "url": ["linkscope", "safecheck", "timelab", "trafilatura", "socid", "gallery-dl"],
    "hash": ["filelab"],
    "domain": ["dns", "rdap", "crtsh", "headers", "dnstwist", "puncia", "waymore", "ipscope"],
    "nip": ["registrypl", "corpscope"],
    "login": ["maigret", "sherlock", "user-scanner", "linkook", "socialscan"],
}
TYPE_PARAM = {"email": ("email", "query", "target"), "phone": ("number", "phone", "target"),
              "ip": ("target", "ip", "host"), "url": ("url", "address", "target"), "domain": ("domain", "target", "host"),
              "login": ("username", "login", "query"), "nip": ("nip", "target"), "coords": ("coords", "target"),
              "hash": ("target",)}


def classify(value: str) -> list[str]:
    v = value.strip()
    types = [t for t, rx in TYPE_PATTERNS if re.fullmatch(rx, v)]
    if {"domain", "email", "ip", "hash", "nip"} & set(types):
        types = [t for t in types if t != "login"]
    return types


def suggest(value: str) -> dict:
    from . import runner
    types = classify(value)
    tools = {t["id"]: t for t in runner.list_tools()}
    out, seen = [], set()
    v = value.strip()
    for ty in types:
        for tid in TYPE_TOOLS.get(ty, []):
            if tid in tools and tid not in seen:
                seen.add(tid)
                t = tools[tid]
                names = [p["name"] for p in t.get("params", [])]
                pname = next((n for n in TYPE_PARAM.get(ty, ()) if n in names), names[0] if names else None)
                val = v.lstrip("@") if ty == "login" else v
                if ty == "phone" and tid == "ignorant":
                    digits = re.sub(r"\D", "", v)
                    inp = {"country_code": digits[:2] if v.startswith("+") else "48", "number": digits[2:] if v.startswith("+") else digits}
                else:
                    inp = {pname: val} if pname else {}
                out.append({"tool": tid, "title": t["title"], "type": ty, "input": inp,
                            "available": t.get("available", True), "group": t.get("group", "")})
    return {"value": v, "types": types, "tools": out}


def slug_ok(s: str) -> str:
    return slugify(s)
