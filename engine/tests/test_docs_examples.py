"""Executes the ```test code blocks of the documentation (DOCUMENTATION_PLAN.md §7) in an isolated AKITA_HOME."""
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
BLOCK = re.compile(r"```test\n(.*?)```", re.S)


def blocks():
    for f in sorted(DOCS.rglob("*.md")):
        for m in BLOCK.finditer(f.read_text(encoding="utf-8")):
            yield f.relative_to(DOCS).as_posix(), [l for l in m.group(1).splitlines() if l.strip() and not l.lstrip().startswith("#")]


class DocExamplesTest(unittest.TestCase):
    def test_examples_run(self):
        found = list(blocks())
        self.assertGreater(len(found), 3)
        by_page: dict[str, list[str]] = {}
        for page, lines in found:
            by_page.setdefault(page, []).extend(lines)
        for page, lines in by_page.items():
            with self.subTest(page=page), tempfile.TemporaryDirectory(prefix="akita-docs-") as home:
                env = {**os.environ, "AKITA_HOME": home, "PYTHONUTF8": "1"}
                for line in lines:
                    argv = shlex.split(line.split("  #")[0])
                    self.assertEqual(argv[0], "akita", f"{page}: {line}")
                    r = subprocess.run([sys.executable, "-m", "akita.cli", *argv[1:]], cwd=ROOT / "engine", env=env,
                                       capture_output=True, text=True, encoding="utf-8", timeout=120)
                    self.assertEqual(r.returncode, 0, f"{page}: {line}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")


if __name__ == "__main__":
    unittest.main()
