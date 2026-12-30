"""Documentation in the terminal: `akita docs`, `akita docs <topic>`, `akita docs search <phrase>`.

Reads the same Markdown files as the HUB (DOCUMENTATION_PLAN.md §5). Location, in order:
AKITA_DOCS environment variable, the repository `docs/` next to the engine, the copy packaged in `akita/docs/`.
Standard library only (ADR-007).
"""
from __future__ import annotations

import os
import re
import shutil
import textwrap
from pathlib import Path

from .core import AkitaError

STAGES = ["plan", "recon", "triage", "collection", "preservation", "verification", "analysis", "report"]
ORDER = {
    "getting-started": ["install", "first-case", "interface-tour", "cli-quickstart"],
    "process": STAGES,
    "reference": ["tools", "cli", "rpc", "data-formats", "data-folders", "settings", "services", "modules", "repositories", "glossary"],
    "explanation": ["methodology", "chain-of-custody", "architecture", "security-model", "ethics-and-law", "from-cat-to-akita", "design-decisions"],
    "project": ["changelog", "roadmap", "contributing", "style-guide", "licenses", "faq", "troubleshooting"],
}
SECTIONS = [("getting-started", "Getting started"), ("process", "Process"), ("how-to", "How-to guides"),
            ("reference", "Reference"), ("explanation", "Explanation"), ("project", "Project")]


def docs_dir() -> Path:
    env = os.environ.get("AKITA_DOCS")
    here = Path(__file__).resolve().parent
    for c in ([Path(env)] if env else []) + [here.parents[1] / "docs", here / "docs"]:
        if (c / "index.md").is_file():
            return c
    raise AkitaError("Documentation not found (set AKITA_DOCS or reinstall the engine)")


def pages(base: Path | None = None) -> dict[str, Path]:
    base = base or docs_dir()
    return {f.relative_to(base).with_suffix("").as_posix(): f for f in sorted(base.rglob("*.md"))
            if "_partials" not in f.parts}


def title(f: Path) -> str:
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return f.stem


def resolve(topic: str) -> str:
    """Topic → page path: path, tool id, stage name or number, or a unique title fragment."""
    ps = pages()
    t = topic.strip().strip("/").removesuffix(".md").replace("\\", "/")
    if t in ("", "index", "home"):
        return "index"
    if t in ps:
        return t
    if t.isdigit() and int(t) < len(STAGES):
        return f"process/{STAGES[int(t)]}"
    for prefix in ("process/", "reference/tools/", "how-to/", "getting-started/", "explanation/", "reference/", "project/"):
        if prefix + t in ps:
            return prefix + t
    low = t.lower()
    hits = [p for p, f in ps.items() if low in title(f).lower() or p.endswith("/" + low)]
    if len(hits) == 1:
        return hits[0]
    sug = hits[:8] or [r["path"] for r in search(t, 5)]
    raise AkitaError(f"No documentation page '{topic}'" + (". Did you mean: " + ", ".join(sug) if sug else ""))


def read(topic: str) -> dict:
    p = resolve(topic)
    f = pages()[p]
    return {"path": p, "title": title(f), "markdown": f.read_text(encoding="utf-8")}


def toc() -> list[dict]:
    ps = pages()
    out = []
    for key, label in SECTIONS:
        items = [{"path": p, "title": title(f)} for p, f in ps.items()
                 if p.startswith(key + "/") and not p.startswith("reference/tools/")]
        order = ORDER.get(key, [])
        items.sort(key=lambda i: (order.index(i["path"].split("/", 1)[1]) if i["path"].split("/", 1)[1] in order else 99, i["title"]))
        if key == "reference":
            n = sum(1 for p in ps if p.startswith("reference/tools/"))
            items.append({"path": "reference/tools", "title": f"Tool pages ({n}): akita docs <tool id>"})
        out.append({"section": key, "title": label, "items": items})
    return out


def _plain(md: str) -> str:
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    md = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return re.sub(r"\s+", " ", re.sub(r"[`*_#>|]", " ", md)).strip()


def search(phrase: str, limit: int = 10) -> list[dict]:
    words = [w for w in re.findall(r"\w+", phrase.lower()) if len(w) > 1]
    if not words:
        return []
    res = []
    for p, f in pages().items():
        md = f.read_text(encoding="utf-8")
        t, text = title(f).lower(), _plain(md)
        heads = " ".join(re.findall(r"^#{2,3} (.+)$", md, re.M)).lower()
        low = text.lower()
        if not all(w in low or w in t for w in words):
            continue
        score = sum(10 * (w in t) + 4 * (w in heads) + min(low.count(w), 5) for w in words)
        if phrase.lower() in low:
            score += 5
        i = max(low.find(words[0]), 0)
        frag = text[max(0, i - 60): i + 100].strip()
        res.append({"path": p, "title": title(f), "score": score, "fragment": ("…" if i > 60 else "") + frag + "…"})
    res.sort(key=lambda r: (-r["score"], r["path"]))
    return res[:limit]


# ------------------------------------------------------------------ terminal rendering
def _inline(s: str) -> str:
    s = re.sub(r"<!--.*?-->", "", s)
    s = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"[image: \1]", s)

    def link(m: re.Match) -> str:
        text, target = m.group(1), m.group(2)
        if target.startswith(("http://", "https://")):
            return f"{text} <{target}>"
        if target.startswith("#"):
            return text
        t = target.split("#")[0].removesuffix(".md")
        t = re.sub(r"^(\.\./)+", "", t)
        return f"{text} <akita docs {t}>" if t else text

    s = re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", link, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s.replace("\\|", "|")


def _table(rows: list[str], width: int) -> list[str]:
    cells = [[_inline(c.strip()) for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows
             if not re.fullmatch(r"\|?[\s:|-]+\|?", r.strip())]
    if not cells:
        return []
    n = max(len(r) for r in cells)
    cells = [r + [""] * (n - len(r)) for r in cells]
    w = [max(len(r[i]) for r in cells) for i in range(n)]
    if sum(w) + 2 * n > width:  # too wide: one record per block
        out = []
        for r in cells[1:]:
            out += [f"  {cells[0][i]}: {r[i]}" for i in range(n) if r[i]] + [""]
        return out
    out = ["  " + "  ".join(r[i].ljust(w[i]) for i in range(n)).rstrip() for r in cells]
    out.insert(1, "  " + "  ".join("-" * w[i] for i in range(n)))
    return out


def render_text(md: str, width: int | None = None) -> str:
    width = width or min(100, shutil.get_terminal_size((100, 24)).columns)
    out: list[str] = []
    lines = re.sub(r"<!--.*?-->\n?", "", md, flags=re.S).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                out.append("    " + lines[i])
                i += 1
            out.append("")
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            out += _table(rows, width) + [""]
            continue
        elif m := re.match(r"^(#{1,4}) (.+)", line):
            t = _inline(m.group(2))
            out += ["", t, ("=" if len(m.group(1)) == 1 else "-") * len(t)] if len(m.group(1)) <= 2 else ["", t]
        elif m := re.match(r"^(\s*)([-*]|\d+\.) (.+)", line):
            ind = m.group(1) + m.group(2) + " "
            out += textwrap.wrap(_inline(m.group(3)), width, initial_indent=ind, subsequent_indent=" " * len(ind))
        elif line.startswith(">"):
            out += textwrap.wrap(_inline(line.lstrip("> ")), width, initial_indent="  | ", subsequent_indent="  | ")
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|```|\||>|\s*([-*]|\d+\.) )", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out += textwrap.wrap(_inline(" ".join(x.strip() for x in para)), width)
        else:
            if out and out[-1] != "":
                out.append("")
        i += 1
    return "\n".join(out).strip() + "\n"


def print_toc(d: list[dict]) -> None:
    print("AKITA documentation — akita docs <topic>, akita docs search <phrase>\n")
    for s in d:
        print(s["title"])
        for it in s["items"]:
            print(f"  {it['path']:<40} {it['title']}")
        print()
