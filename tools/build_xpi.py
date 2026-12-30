"""Builds extension XPIs from extension/<name>/ into dist/ (ZIP paths with '/', deterministic dates)
and checks basic Firefox/LibreWolf MV3 manifest rules."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "extension"
DIST = ROOT / "dist"
FIXED = (2026, 1, 1, 0, 0, 0)


def check(d: Path) -> list[str]:
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    errs = []
    if m.get("manifest_version") != 3:
        errs.append("manifest_version != 3")
    if "service_worker" in m.get("background", {}):
        errs.append("LibreWolf/Firefox: use background.scripts, not service_worker")
    gid = m.get("browser_specific_settings", {}).get("gecko", {}).get("id", "")
    if not re.fullmatch(r"[a-z0-9-]+@akita-cat", gid):
        errs.append(f"gecko.id does not follow the *@akita-cat convention: {gid!r}")
    if not re.fullmatch(r"\d+(\.\d+){0,3}", m.get("version", "")):
        errs.append("version must be numeric (e.g. 0.1.0)")
    refs = list(m.get("background", {}).get("scripts", []))
    refs += [v for v in m.get("icons", {}).values()]
    for html in d.rglob("*.html"):
        refs += [str(html.relative_to(d).parent / s).replace("\\", "/").lstrip("./")
                 for s in re.findall(r'(?:src|href)="([^":#]+)"', html.read_text(encoding="utf-8"))]
        if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html.read_text(encoding="utf-8")):
            errs.append(f"{html.name}: skrypt inline (zablokuje CSP)")
    for r in refs:
        if not (d / r).exists():
            errs.append(f"missing file: {r}")
    return errs


def build(d: Path) -> Path:
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    DIST.mkdir(exist_ok=True)
    name = d.parent.name if d.name == "build" else d.name
    out = DIST / f"akita-{name}-{m.get('version_name', m['version'])}.xpi"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in d.rglob("*") if p.is_file()):
            zi = zipfile.ZipInfo(f.relative_to(d).as_posix(), FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, f.read_bytes())
    return out


def compile_ts(src: Path) -> Path:
    """Extension with package.json: npm ci (when node_modules is missing) + npm run build → src/build."""
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit(f"{src.name}: wymagany Node.js 20+ (npm) do kompilacji TypeScript: https://nodejs.org")
    if not (src / "node_modules").exists():
        subprocess.run([npm, "ci", "--no-fund", "--no-audit"], cwd=src, check=True)
    subprocess.run([npm, "run", "build", "--silent"], cwd=src, check=True)
    return src / "build"


def sources() -> list[Path]:
    out = []
    for p in sorted(EXT.iterdir()):
        if (p / "package.json").exists():
            out.append(compile_ts(p))
        elif (p / "manifest.json").exists():
            out.append(p)
    return out


def main() -> int:
    bad = 0
    for d in sources():
        errs = check(d)
        if errs:
            bad += 1
            print(f"[ERROR] {d}:\n  - " + "\n  - ".join(errs))
            continue
        out = build(d)
        print(f"[OK] {out.relative_to(ROOT)}  sha256 {hashlib.sha256(out.read_bytes()).hexdigest()}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
