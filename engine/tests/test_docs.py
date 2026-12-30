"""Documentation coverage (DOCUMENTATION_PLAN.md §7): every tool, CLI command and RPC method has a page; no dead links."""
import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
spec = importlib.util.spec_from_file_location("build_docs", ROOT / "tools" / "build_docs.py")
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)


class DocsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools = bd.gen_tools()
        cls.cmds = bd.gen_cli()
        cls.methods = bd.gen_rpc()
        bd.gen_catalogs()

    def test_every_tool_has_page(self):
        ids = json.loads((ROOT / "engine" / "akita" / "tools.json").read_text(encoding="utf-8"))["tools"]
        missing = [t for t in ids if not (DOCS / "reference" / "tools" / f"{t}.md").exists()]
        self.assertEqual(missing, [])

    def test_every_cli_command_documented(self):
        text = (DOCS / "reference" / "cli.md").read_text(encoding="utf-8")
        self.assertGreater(len(self.cmds), 40)
        self.assertEqual([c for c in self.cmds if f"`akita {c}`" not in text], [])

    def test_every_rpc_method_documented(self):
        src = (ROOT / "engine" / "akita" / "host.py").read_text(encoding="utf-8")
        found = set(re.findall(r'method == "([\w.]+)"', src)) | set(re.findall(r'^\s*"([\w.]+)": lambda', src, re.M))
        text = (DOCS / "reference" / "rpc.md").read_text(encoding="utf-8")
        self.assertEqual(sorted(m for m in found if f"`{m}`" not in text), [])

    def test_stage_pages_exist(self):
        for st in ("plan", "recon", "triage", "collection", "preservation", "verification", "analysis", "report"):
            self.assertTrue((DOCS / "process" / f"{st}.md").exists(), st)

    def test_size_in_xpi(self):  # DOCUMENTATION_PLAN.md §6.1: at most ~1.5 MB added to the XPI
        import zlib
        total = sum(len(zlib.compress(f.read_bytes(), 9)) for f in DOCS.rglob("*") if f.is_file())
        self.assertLess(total, 1_500_000, f"{total} B compressed")

    def test_no_todo_left(self):
        left = [f.relative_to(DOCS).as_posix() for f in DOCS.rglob("*.md") if "TODO" in f.read_text(encoding="utf-8")]
        self.assertEqual(left, [])

    def test_no_dead_internal_links(self):
        self.assertEqual(bd.check_links(), [])


if __name__ == "__main__":
    unittest.main()
