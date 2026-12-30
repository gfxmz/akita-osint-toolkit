"""Generuje extension/hub/static/repos.json z awesome-osint-repos (MIT) – tylko repozytoria z licencją open source."""
import csv, json, os, sys, pathlib, collections
SRC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.environ["TEMP"] + "/awesome-osint-repos/osint-repositories.csv")
OSS = {"MIT","GPL-3.0","Apache-2.0","AGPL-3.0","BSD-3-Clause","GPL-2.0","MPL-2.0","BSD-2-Clause","Unlicense","EUPL-1.2","LGPL-3.0","LGPL-2.1","ISC","0BSD"}
tools = json.loads(pathlib.Path("engine/akita/tools.json").read_text(encoding="utf-8"))["tools"]
integ = {v["homepage"].lower().rstrip("/"): k for k, v in tools.items() if v.get("homepage")}
groups = collections.defaultdict(list); skipped = collections.Counter()
for r in csv.DictReader(SRC.open(encoding="utf-8")):
    lic = r["License"].strip()
    if lic not in OSS: skipped[lic or "brak"] += 1; continue
    if r.get("Archived") == "true": skipped["archiwum"] += 1; continue
    cat = (r["Categories"] or "Inne").split(";")[0].split(",")[0].strip()
    url = r["Repository"].strip()
    groups[cat].append([r["Project"], url, r["Description"], lic, int(r["Stars"] or 0), r["Target Input"], integ.get(url.lower().rstrip("/"), "")])
out = [{"t": c, "items": sorted(v, key=lambda x: -x[4])} for c, v in sorted(groups.items(), key=lambda x: -len(x[1]))]
for dst in ("extension/hub/static/repos.json", "engine/akita/data/repos.json"):
    pathlib.Path(dst).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
n = sum(len(g["items"]) for g in out)
print(f"repos.json: {n} repozytoriów, {len(out)} kategorii, zintegrowane: {sum(1 for g in out for i in g['items'] if i[6])}; pominięte: {dict(skipped)}")
