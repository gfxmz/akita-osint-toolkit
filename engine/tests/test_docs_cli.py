"""`akita docs` and TUI F1 (DOCUMENTATION_PLAN.md §6.1)."""
import asyncio
import contextlib
import io
import json
import unittest

from akita import docs
from akita.cli import build_parser, run
from akita.core import AkitaError


class _Eng:  # `akita docs` does not touch the engine
    def current_case(self, required=True):
        return None


def cli(*argv):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        try:
            code = run(build_parser().parse_args(list(argv)), _Eng())
        except AkitaError as x:
            print(f"akita: {x}", file=__import__("sys").stderr)
            code = 1
    return code, o.getvalue(), e.getvalue()


class DocsCliTest(unittest.TestCase):
    def test_toc(self):
        code, out, _ = cli("docs")
        self.assertEqual(code, 0)
        for s in ("Getting started", "Process", "Reference", "process/plan"):
            self.assertIn(s, out)
        self.assertLess(out.index("process/plan"), out.index("process/report"), "stages in order")

    def test_topics(self):
        self.assertEqual(docs.resolve("how-to/verify-a-photo"), "how-to/verify-a-photo")
        self.assertEqual(docs.resolve("dns"), "reference/tools/dns")
        self.assertEqual(docs.resolve("2"), "process/triage")
        self.assertEqual(docs.resolve("triage"), "process/triage")
        self.assertEqual(docs.resolve(""), "index")
        code, out, _ = cli("docs", "triage")
        self.assertEqual(code, 0)
        self.assertIn("Stage 2 — Triage\n================", out)
        self.assertNotIn("<!--", out)

    def test_search(self):
        r = docs.search("triage")
        self.assertEqual(r[0]["path"], "process/triage")
        code, out, _ = cli("docs", "search", "hash", "chain", "-n", "3")
        self.assertEqual(code, 0)
        self.assertLessEqual(out.count("  —  "), 3)

    def test_json(self):
        code, out, _ = cli("--json", "docs", "dns")
        d = json.loads(out)
        self.assertEqual(d["path"], "reference/tools/dns")
        self.assertTrue(d["markdown"].lstrip().startswith("<!--"))
        code, out, _ = cli("--json", "docs", "search", "logvault")
        self.assertTrue(json.loads(out))

    def test_unknown(self):
        code, _, err = cli("docs", "no-such-topic-xyz")
        self.assertEqual(code, 1)
        self.assertIn("No documentation page", err)

    def test_parity_every_stage_and_tool(self):
        from akita import runner
        from akita.board import STAGE_IDS
        for i, s in enumerate(STAGE_IDS):
            self.assertEqual(docs.resolve(s), f"process/{s}")
            self.assertEqual(docs.resolve(str(i)), f"process/{s}")
        for t in runner.list_tools():  # a stage wins over a tool of the same name ("report"); tools/<id> always works
            want = f"process/{t['id']}" if t["id"] in STAGE_IDS else f"reference/tools/{t['id']}"
            self.assertEqual(docs.resolve(t["id"]), want, t["id"])
            self.assertEqual(docs.resolve("tools/" + t["id"]), f"reference/tools/{t['id']}")

    def test_render(self):
        txt = docs.render_text("# T\n\n| a | b |\n|---|---|\n| 1 | [x](../y.md) |\n\n```\ncode\n```\n")
        self.assertIn("T\n=", txt)
        self.assertIn("x <akita docs y>", txt)
        self.assertIn("    code", txt)


class TuiHelpTest(unittest.TestCase):
    def test_f1(self):
        try:
            import textual  # noqa: F401
        except ImportError:
            self.skipTest("textual not installed")
        import os
        import tempfile
        from akita.tui import build_app

        async def go():
            app = build_app()
            async with app.run_test() as pilot:
                await pilot.press("2")
                await pilot.press("f1")
                await pilot.pause()
                self.assertEqual(type(app.screen).__name__, "HelpScreen")
                self.assertIn("Triage", str(app.screen.query_one("#helptext").render()))
                await pilot.press("escape")

        with tempfile.TemporaryDirectory() as d:
            old = os.environ.get("AKITA_HOME")
            os.environ["AKITA_HOME"] = d
            try:
                from akita.core import Engine
                e = Engine()
                e.new_case("TUI docs")
                e.close()
                asyncio.run(go())
            finally:
                if old is None:
                    os.environ.pop("AKITA_HOME", None)
                else:
                    os.environ["AKITA_HOME"] = old


if __name__ == "__main__":
    unittest.main()
