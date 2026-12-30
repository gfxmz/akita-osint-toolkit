"""Tablica sprawy i proces dochodzenia (Protokół z Berkeley + cykl wywiadowczy).

Wspólny model dla HUB i CLI. Stan sprawy: <AKITA_HOME>/tablica/<sprawa>.json.
Każda zmiana trafia do LogVault z etapem procesu (pole "etap"), więc dziennik
dokumentuje przebieg dochodzenia faza po fazie (Berkeley Protocol, §140).

Etapy:
  0 plan          – pytania badawcze, zakres, hipotezy, ograniczenia
  1 rozpoznanie   – wyszukiwanie i monitorowanie
  2 ocena         – ocena wstępna: zbierać czy nie (minimalizacja danych)
  3 zbieranie     – zrzuty, HTML, wyniki narzędzi
  4 zabezpieczenie– SHA-256, LogVault, znaczniki czasu RFC 3161
  5 weryfikacja   – źródło, plik, treść (kod Admiralicji A–F / 1–6)
  6 analiza       – graf, mapa, oś czasu, hipotezy, luki
  7 raport        – wnioski z odniesieniami do dowodów
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .core import AkitaError, Engine, now, slugify

STAGES = [
    ("plan", "Plan"), ("rozpoznanie", "Rozpoznanie"), ("ocena", "Ocena wstępna"), ("zbieranie", "Zbieranie"),
    ("zabezpieczenie", "Zabezpieczenie"), ("weryfikacja", "Weryfikacja"), ("analiza", "Analiza"), ("raport", "Raport"),
]
STAGE_IDS = [s for s, _ in STAGES]
COLUMNS = {"todo": "Do zrobienia", "doing": "W toku", "done": "Ustalone"}
SOURCE_GRADES = {
    "A": "całkowicie wiarygodne", "B": "zazwyczaj wiarygodne", "C": "dość wiarygodne",
    "D": "zazwyczaj niewiarygodne", "E": "niewiarygodne", "F": "nie da się ocenić",
}
INFO_GRADES = {
    "1": "potwierdzona innymi źródłami", "2": "prawdopodobnie prawdziwa", "3": "możliwie prawdziwa",
    "4": "wątpliwa", "5": "nieprawdopodobna", "6": "nie da się ocenić",
}
VERDICTS = ("w toku", "zweryfikowany", "odrzucony")
PIN_KINDS = ("notatka", "dowod", "url", "osoba", "konto", "domena", "ip", "miejsce", "wynik", "tekst")


def _id(prefix: str) -> str:
    return f"{prefix}-{os.urandom(3).hex()}"


def stage_id(v) -> str:
    """Przyjmuje numer (0–7), identyfikator albo nazwę etapu."""
    s = str(v).strip().lower()
    if s.isdigit() and int(s) < len(STAGES):
        return STAGE_IDS[int(s)]
    for sid, name in STAGES:
        if s in (sid, name.lower()):
            return sid
    raise AkitaError(f"Nieznany etap: {v!r} (dozwolone 0–7 albo {', '.join(STAGE_IDS)})")


def empty_board() -> dict:
    return {"format": "akita-tablica/1", "plan": {"pytania": [], "zakres": "", "hipotezy": [], "ograniczenia": ""},
            "tasks": [], "pins": [], "triage": [], "verify": {}}


class Board:
    def __init__(self, eng: Engine, case: str | None = None):
        self.eng = eng
        self.case = case or eng.current_case()
        if not eng.get_case(self.case):
            raise AkitaError(f"Nie ma sprawy: {self.case}")
        self.path = eng.paths.home / "tablica" / f"{self.case}.json"

    # ------------------------------------------------------------ zapis
    def load(self) -> dict:
        if not self.path.exists():
            return empty_board()
        d = json.loads(self.path.read_text(encoding="utf-8"))
        base = empty_board()
        base.update(d)
        return base

    def _save(self, d: dict, action: str, params: dict, stage: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
        self.eng.log(action, {**params, "etap": stage}, case=self.case)

    # ------------------------------------------------------------ plan (etap 0)
    def plan_set(self, pytania: list[str] | None = None, zakres: str | None = None,
                 ograniczenia: str | None = None, hipoteza: str | None = None) -> dict:
        d = self.load()
        pl = d["plan"]
        if pytania is not None:
            pl["pytania"] = [q.strip() for q in pytania if q.strip()]
        if zakres is not None:
            pl["zakres"] = zakres.strip()
        if ograniczenia is not None:
            pl["ograniczenia"] = ograniczenia.strip()
        if hipoteza:
            pl["hipotezy"].append({"id": _id("h"), "tekst": hipoteza.strip(), "status": "otwarta", "created": now()})
        self._save(d, "plan.set", {"pytania": len(pl["pytania"]), "hipotezy": len(pl["hipotezy"])}, "plan")
        return pl

    def hypothesis_set(self, hid: str, status: str) -> dict:
        if status not in ("otwarta", "potwierdzona", "obalona"):
            raise AkitaError("Status hipotezy: otwarta | potwierdzona | obalona")
        d = self.load()
        h = next((x for x in d["plan"]["hipotezy"] if x["id"] == hid), None)
        if not h:
            raise AkitaError(f"Nie ma hipotezy {hid}")
        h["status"], h["updated"] = status, now()
        self._save(d, "plan.hypothesis", {"id": hid, "status": status}, "analiza")
        return h

    # ------------------------------------------------------------ zadania
    def task_add(self, title: str, stage="rozpoznanie", tool: str | None = None, input: dict | None = None,
                 column: str = "todo", note: str = "") -> dict:
        if not title.strip():
            raise AkitaError("Zadanie musi mieć tytuł")
        if column not in COLUMNS:
            raise AkitaError(f"Kolumna: {', '.join(COLUMNS)}")
        d = self.load()
        t = {"id": _id("z"), "title": title.strip(), "stage": stage_id(stage), "column": column,
             "tool": tool or None, "input": input or {}, "job": None, "note": note, "result": "",
             "created": now(), "updated": now()}
        d["tasks"].append(t)
        self._save(d, "task.add", {"id": t["id"], "title": t["title"], "tool": tool}, t["stage"])
        return t

    def _task(self, d: dict, tid: str) -> dict:
        t = next((x for x in d["tasks"] if x["id"] == tid or x["id"].endswith(tid)), None)
        if not t:
            raise AkitaError(f"Nie ma zadania {tid}")
        return t

    def task_update(self, tid: str, **ch) -> dict:
        d = self.load()
        t = self._task(d, tid)
        if "column" in ch and ch["column"] is not None and ch["column"] not in COLUMNS:
            raise AkitaError(f"Kolumna: {', '.join(COLUMNS)}")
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
        """Uruchamia narzędzie zadania w tle; zadanie przechodzi do „W toku”."""
        from . import runner
        d = self.load()
        t = self._task(d, tid)
        if not t.get("tool"):
            raise AkitaError("Zadanie nie ma przypisanego narzędzia")
        job = runner.start_job(self.eng, t["tool"], t.get("input") or {}, case=self.case, route=route)
        return self.task_update(t["id"], column="doing", job=job["id"])

    def sync_jobs(self) -> int:
        """Zadania „W toku” z zakończonym przebiegiem przechodzą do „Ustalone” (lub wracają przy błędzie)."""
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
                t["result"] = f"{st['status']}, plików: {st.get('files', 0)}"
                t["updated"] = now()
                changed += 1
        if changed:
            self._save(d, "task.sync", {"changed": changed}, "zbieranie")
        return changed

    # ------------------------------------------------------------ przypięte
    def pin_add(self, kind: str, label: str, ref: str = "") -> dict:
        if kind not in PIN_KINDS:
            raise AkitaError(f"Rodzaj: {', '.join(PIN_KINDS)}")
        d = self.load()
        p = {"id": _id("p"), "kind": kind, "label": label.strip()[:300], "ref": ref.strip()[:2000], "created": now()}
        d["pins"].append(p)
        self._save(d, "pin.add", {"id": p["id"], "kind": kind, "label": p["label"]}, "analiza")
        return p

    def pin_delete(self, pid: str) -> dict:
        d = self.load()
        p = next((x for x in d["pins"] if x["id"] == pid or x["id"].endswith(pid)), None)
        if not p:
            raise AkitaError(f"Nie ma przypiętego elementu {pid}")
        d["pins"].remove(p)
        self._save(d, "pin.delete", {"id": p["id"]}, "analiza")
        return {"deleted": p["id"]}

    # ------------------------------------------------------------ ocena wstępna (etap 2)
    def triage_add(self, ref: str, label: str = "", source: str = "") -> dict:
        d = self.load()
        it = {"id": _id("o"), "ref": ref.strip()[:2000], "label": (label or ref).strip()[:300], "source": source,
              "status": "do oceny", "reason": "", "created": now(), "decided": None}
        d["triage"].append(it)
        self._save(d, "triage.add", {"id": it["id"], "ref": it["ref"]}, "rozpoznanie")
        return it

    def triage_decide(self, iid: str, decision: str, reason: str) -> dict:
        if decision not in ("zbierz", "odrzuć", "odrzuc"):
            raise AkitaError("Decyzja: zbierz | odrzuć")
        if not reason.strip():
            raise AkitaError("Ocena wstępna wymaga uzasadnienia (istotność, proporcjonalność, prywatność)")
        d = self.load()
        it = next((x for x in d["triage"] if x["id"] == iid or x["id"].endswith(iid)), None)
        if not it:
            raise AkitaError(f"Nie ma pozycji {iid}")
        it["status"] = "zbierz" if decision == "zbierz" else "odrzucone"
        it["reason"], it["decided"] = reason.strip(), now()
        self._save(d, "triage.decide", {"id": it["id"], "decyzja": it["status"], "uzasadnienie": it["reason"]}, "ocena")
        if it["status"] == "zbierz":
            self.task_add(f"Zabezpiecz: {it['label']}", "zbieranie", note=it["ref"])
        return it

    # ------------------------------------------------------------ weryfikacja (etap 5)
    def verify_set(self, sha: str, source: str | None = None, info: str | None = None, file: str | None = None,
                   content: str | None = None, verdict: str | None = None, note: str | None = None) -> dict:
        ev = {e["sha256"]: e for e in self.eng.list_evidence(self.case)}
        full = next((s for s in ev if s == sha or s.startswith(sha)), None) if len(sha) >= 6 else None
        if not full:
            raise AkitaError(f"Nie ma dowodu {sha} w sprawie {self.case}")
        if source and source.upper() not in SOURCE_GRADES:
            raise AkitaError("Ocena źródła: A–F")
        if info and str(info) not in INFO_GRADES:
            raise AkitaError("Ocena informacji: 1–6")
        if verdict and verdict not in VERDICTS:
            raise AkitaError(f"Werdykt: {' | '.join(VERDICTS)}")
        d = self.load()
        card = d["verify"].get(full) or {"source": "", "info": "", "file": "", "content": "", "verdict": "w toku", "note": ""}
        for k, v in (("source", source and source.upper()), ("info", info and str(info)), ("file", file),
                     ("content", content), ("verdict", verdict), ("note", note)):
            if v is not None:
                card[k] = v
        card["updated"] = now()
        card["name"] = ev[full].get("original_name", "")
        d["verify"][full] = card
        self._save(d, "verify.set", {"sha256": full, "ocena": f"{card['source']}{card['info']}", "werdykt": card["verdict"]},
                   "weryfikacja")
        return {"sha256": full, **card}

    # ------------------------------------------------------------ stan
    def status(self) -> dict:
        from . import runner
        self.sync_jobs()
        d = self.load()
        ev = self.eng.list_evidence(self.case)
        ver = d["verify"]
        unverified = [e for e in ev if (ver.get(e["sha256"]) or {}).get("verdict") != "zweryfikowany"]
        jobs = [j for j in runner.list_jobs(self.case, 50) if j.get("status") in ("running", "prepared")]
        cols = {c: sum(1 for t in d["tasks"] if t["column"] == c) for c in COLUMNS}
        per_stage = {s: sum(1 for t in d["tasks"] if t["stage"] == s and t["column"] != "done") for s in STAGE_IDS}
        counters = {
            "plan": len(d["plan"]["pytania"]),
            "rozpoznanie": per_stage["rozpoznanie"],
            "ocena": sum(1 for x in d["triage"] if x["status"] == "do oceny"),
            "zbieranie": len(jobs) + per_stage["zbieranie"],
            "zabezpieczenie": len(ev),
            "weryfikacja": len(unverified),
            "analiza": sum(1 for h in d["plan"]["hipotezy"] if h["status"] == "otwarta"),
            "raport": len(self.eng.list_notes(self.case)),
        }
        warn = []
        if not d["plan"]["pytania"]:
            warn.append("Brak pytań badawczych (etap 0 – Plan).")
        if counters["ocena"]:
            warn.append(f"Czeka na ocenę wstępną: {counters['ocena']}.")
        if unverified:
            warn.append(f"Dowody bez pozytywnej weryfikacji: {len(unverified)} – nie powinny trafić do wniosków.")
        # etap bieżący: pierwszy z zaległościami, w kolejności procesu
        order = ["plan", "ocena", "zbieranie", "weryfikacja", "analiza"]
        current = next((s for s in order if (s == "plan" and not counters["plan"]) or (s != "plan" and counters[s])),
                       "raport" if ev else "rozpoznanie")
        return {"case": self.case, "title": self.eng.get_case(self.case)["title"], "stage": current,
                "stages": [{"id": s, "name": n, "n": counters[s]} for s, n in STAGES],
                "columns": cols, "jobs": jobs, "warnings": warn, "pins": len(d["pins"]),
                "log": self.eng.log_entries(self.case, 8)}

    def full(self) -> dict:
        self.sync_jobs()
        d = self.load()
        return {**d, "status": self.status(), "stages": [{"id": s, "name": n} for s, n in STAGES], "columns": COLUMNS,
                "grades": {"source": SOURCE_GRADES, "info": INFO_GRADES}}


# ---------------------------------------------------------------- podpowiedzi
TYPE_PATTERNS = [
    ("email", r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"),
    ("telefon", r"^\+?[0-9][0-9 ()-]{6,18}$"),
    ("ip", r"^(\d{1,3}\.){3}\d{1,3}$|^[0-9a-fA-F:]{3,39}:[0-9a-fA-F]{0,4}$"),
    ("wspolrzedne", r"^-?\d{1,2}\.\d+\s*,\s*-?\d{1,3}\.\d+$"),
    ("url", r"^https?://\S+$"),
    ("hash", r"^[0-9a-fA-F]{32}$|^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$"),
    ("domena", r"^(?=.{1,253}$)([A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}$"),
    ("nip", r"^\d{3}-?\d{3}-?\d{2}-?\d{2}$|^\d{10}$"),
    ("login", r"^@?[A-Za-z0-9._-]{2,64}$"),
]
TYPE_TOOLS = {
    "email": ["holehe", "socialscan", "mailscope", "permutator"],
    "telefon": ["phonescope", "ignorant", "tg-phone"],
    "ip": ["ipscope", "rdap", "traceroute"],
    "wspolrzedne": ["geoconvert", "geoquery", "gnomon", "eter"],
    "url": ["linkscope", "safecheck", "timelab", "trafilatura", "socid", "gallery-dl"],
    "hash": ["filelab"],
    "domena": ["dns", "rdap", "crtsh", "headers", "dnstwist", "puncia", "waymore", "ipscope"],
    "nip": ["registrypl", "corpscope"],
    "login": ["maigret", "sherlock", "user-scanner", "linkook", "socialscan"],
}
TYPE_PARAM = {"email": ("email", "zapytanie", "trop"), "telefon": ("numer", "telefon", "trop"),
              "ip": ("trop", "ip", "cel"), "url": ("url", "adres", "trop"), "domena": ("domena", "trop", "cel"),
              "login": ("username", "login", "zapytanie"), "nip": ("nip", "trop"), "wspolrzedne": ("wspolrzedne", "trop"),
              "hash": ("trop",)}


def classify(value: str) -> list[str]:
    v = value.strip()
    types = [t for t, rx in TYPE_PATTERNS if re.fullmatch(rx, v)]
    if {"domena", "email", "ip", "hash", "nip"} & set(types):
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
                if ty == "telefon" and tid == "ignorant":
                    digits = re.sub(r"\D", "", v)
                    inp = {"kierunkowy": digits[:2] if v.startswith("+") else "48", "numer": digits[2:] if v.startswith("+") else digits}
                else:
                    inp = {pname: val} if pname else {}
                out.append({"tool": tid, "title": t["title"], "type": ty, "input": inp,
                            "available": t.get("available", True), "group": t.get("group", "")})
    return {"value": v, "types": types, "tools": out}


def slug_ok(s: str) -> str:
    return slugify(s)
