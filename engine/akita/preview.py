"""Podgląd wyników przebiegów jako tabela (kolumny + wiersze) dla HUB i CLI.
Obsługuje CSV/TSV, JSONL i JSON (lista obiektów, obiekt z listą, obiekt płaski)."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from .core import AkitaError

MAX_ROWS = 1000
MAX_CELL = 600
DATA_EXT = {".csv", ".tsv", ".jsonl", ".ndjson", ".json"}


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (list, tuple)) and all(not isinstance(x, (dict, list)) for x in v):
        s = ", ".join(str(x) for x in v)
    elif isinstance(v, (dict, list)):
        s = json.dumps(v, ensure_ascii=False)
    else:
        s = str(v)
    return s if len(s) <= MAX_CELL else s[:MAX_CELL] + "…"


def _flatten(d: dict, prefix: str = "", depth: int = 0) -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict) and depth < 2 and v:
            out.update(_flatten(v, key + ".", depth + 1))
        else:
            out[key] = v
    return out


def _rows_from_objects(objs: list) -> tuple[list[str], list[list[str]]]:
    cols: list[str] = []
    flat = []
    for o in objs:
        f = _flatten(o) if isinstance(o, dict) else {"wartość": o}
        flat.append(f)
        for k in f:
            if k not in cols:
                cols.append(k)
    return cols, [[_cell(f.get(c)) for c in cols] for f in flat]


def _score(lst: list) -> int:
    # listy rekordów (obiektów) wygrywają z listami pojedynczych wartości
    return len(lst) + (100_000 if lst and isinstance(lst[0], dict) else 0)


def _biggest_list(d: dict, path: str = "") -> tuple[str, list] | None:
    best = None
    for k, v in d.items():
        p = f"{path}{k}"
        cand = (p, v) if isinstance(v, list) and v else (_biggest_list(v, p + ".") if isinstance(v, dict) and k != "raw" else None)
        if cand and (len(cand[1]) > 3 or isinstance(cand[1][0], dict)) and (not best or _score(cand[1]) > _score(best[1])):
            best = cand
    return best


def table_from_json(data) -> dict:
    if isinstance(data, list):
        cols, rows = _rows_from_objects(data[:MAX_ROWS])
        return {"columns": cols, "rows": rows, "total": len(data), "summary": {}}
    if isinstance(data, dict):
        data = {k: v for k, v in data.items() if k != "raw"}  # surowa odpowiedź API zostaje w pliku-dowodzie
        big = _biggest_list(data)
        if big:
            path, lst = big
            # podsumowanie: tylko proste pola najwyższego poziomu (bez zagnieżdżonych sekcji technicznych)
            summary = {k: _cell(v) for k, v in data.items()
                       if k != path and not isinstance(v, (list, dict))}
            cols, rows = _rows_from_objects(lst[:MAX_ROWS])
            if cols == ["wartość"]:
                cols = [path.split(".")[-1]]
            return {"columns": cols, "rows": rows, "total": len(lst), "summary": summary, "list_path": path}
        flat = _flatten(data)
        return {"columns": ["pole", "wartość"], "rows": [[k, _cell(v)] for k, v in flat.items()],
                "total": len(flat), "summary": {}}
    return {"columns": ["wartość"], "rows": [[_cell(data)]], "total": 1, "summary": {}}


def table_from_file(f: Path) -> dict:
    ext = f.suffix.lower()
    if ext in (".csv", ".tsv"):
        with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
            sample = fh.read(65536)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|") if ext == ".csv" else csv.excel_tab
            except csv.Error:
                dialect = csv.excel
            r = csv.reader(fh, dialect)
            header = next(r, [])
            rows, total = [], 0
            for row in r:
                total += 1
                if len(rows) < MAX_ROWS:
                    rows.append([_cell(x) for x in row] + [""] * (len(header) - len(row)))
        return {"columns": header, "rows": rows, "total": total, "summary": {}}
    if ext in (".jsonl", ".ndjson"):
        objs, total, bad = [], 0, 0
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                total += 1
                if len(objs) < MAX_ROWS:
                    try:
                        objs.append(json.loads(line))
                    except json.JSONDecodeError:
                        bad += 1
        cols, rows = _rows_from_objects(objs)
        return {"columns": cols, "rows": rows, "total": total, "summary": {"błędne linie": bad} if bad else {}}
    if ext == ".json":
        if f.stat().st_size > 50_000_000:
            raise AkitaError("Plik JSON za duży na podgląd (>50 MB)")
        return table_from_json(json.loads(f.read_text(encoding="utf-8", errors="replace")))
    raise AkitaError(f"Brak podglądu tabelarycznego dla {ext}")


def result_files(out: Path) -> list[dict]:
    files = []
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.suffix.lower() in DATA_EXT and "_wejscie" not in f.relative_to(out).parts:
            rel = f.relative_to(out).as_posix()
            files.append({"rel": rel, "size": f.stat().st_size, "meta": rel.startswith("_")})
    # najpierw dane, potem pliki techniczne (_manifest.json)
    return sorted(files, key=lambda x: (x["meta"], x["rel"]))


def job_result(out: Path, rel: str | None = None) -> dict:
    out = out.resolve()
    files = result_files(out)
    if not files:
        return {"files": [], "file": None, "table": None}
    rel = rel or files[0]["rel"]
    f = (out / rel).resolve()
    if out not in f.parents or not f.is_file():
        raise AkitaError("Plik spoza folderu przebiegu")
    return {"files": files, "file": rel, "table": table_from_file(f)}
