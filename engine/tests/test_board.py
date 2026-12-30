"""Tablica, proces dochodzenia i zgodność HUB ↔ CLI."""
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

HOME = tempfile.mkdtemp(prefix="akita-board-")
os.environ["AKITA_HOME"] = HOME

from akita.board import Board, classify, stage_id, suggest  # noqa: E402
from akita.cli import build_parser  # noqa: E402
from akita.cli_process import PARITY, graph_export, sources  # noqa: E402
from akita.core import AkitaError, Engine  # noqa: E402
from akita import host  # noqa: E402


class BoardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eng = Engine()
        cls.eng.new_case("Tablica test")

    @classmethod
    def tearDownClass(cls):
        cls.eng.close()
        shutil.rmtree(HOME, ignore_errors=True)

    def test_stage_ids(self):
        self.assertEqual(stage_id(0), "plan")
        self.assertEqual(stage_id("Ocena wstępna"), "ocena")
        with self.assertRaises(AkitaError):
            stage_id(9)

    def test_task_flow_logged(self):
        b = Board(self.eng)
        n0 = len(self.eng.log_entries(b.case))
        t = b.task_add("Sprawdzić domenę", "rozpoznanie")
        b.task_update(t["id"], column="doing")
        b.task_update(t["id"], column="done", result="ok")
        d = b.load()
        self.assertEqual(next(x for x in d["tasks"] if x["id"] == t["id"])["column"], "done")
        log = self.eng.log_entries(b.case)[n0:]
        self.assertEqual([e["action"] for e in log], ["task.add", "task.update", "task.update"])
        self.assertIn('"etap":"rozpoznanie"', log[0]["params"])
        self.assertTrue(self.eng.log_verify()["ok"])

    def test_triage_requires_reason_and_creates_task(self):
        b = Board(self.eng)
        it = b.triage_add("https://example.com", "Strona")
        with self.assertRaises(AkitaError):
            b.triage_decide(it["id"], "zbierz", "  ")
        b.triage_decide(it["id"], "zbierz", "istotne")
        self.assertTrue(any(t["title"] == "Zabezpiecz: Strona" and t["stage"] == "zbieranie" for t in b.load()["tasks"]))

    def test_verification_card(self):
        b = Board(self.eng)
        f = Path(HOME) / "d.txt"
        f.write_text("dowód", encoding="utf-8")
        sha = self.eng.add_evidence(f, "test", b.case)["sha256"]
        self.assertTrue(any("bez pozytywnej weryfikacji" in w for w in b.status()["warnings"]))
        with self.assertRaises(AkitaError):
            b.verify_set(sha, source="Z")
        c = b.verify_set(sha[:12], source="b", info="2", verdict="zweryfikowany")
        self.assertEqual((c["source"], c["info"]), ("B", "2"))
        self.assertFalse(any("bez pozytywnej weryfikacji" in w for w in b.status()["warnings"]))

    def test_plan_and_status(self):
        b = Board(self.eng)
        b.plan_set(["Kto?"], "zakres", "tylko publiczne", "H1")
        st = b.status()
        self.assertEqual(len(st["stages"]), 8)
        self.assertEqual(st["stages"][0]["n"], 1)
        h = b.load()["plan"]["hipotezy"][0]
        self.assertEqual(b.hypothesis_set(h["id"], "obalona")["status"], "obalona")

    def test_pins(self):
        b = Board(self.eng)
        p = b.pin_add("domena", "example.com", "https://example.com")
        b.pin_delete(p["id"])
        with self.assertRaises(AkitaError):
            b.pin_add("cokolwiek", "x")


class SuggestTest(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify("jan@example.com"), ["email"])
        self.assertEqual(classify("example.com"), ["domena"])
        self.assertIn("telefon", classify("+48 601 234 567"))
        self.assertEqual(classify("54.35, 18.65"), ["wspolrzedne"])
        self.assertEqual(classify("torvalds"), ["login"])

    def test_suggest_inputs_match_params(self):
        from akita import runner
        tools = {t["id"]: t for t in runner.list_tools()}
        for v in ("example.com", "jan@example.com", "torvalds", "https://example.com/a", "8.8.8.8"):
            for s in suggest(v)["tools"]:
                names = {p["name"] for p in tools[s["tool"]]["params"]}
                self.assertTrue(set(s["input"]) <= names, (v, s))


class ParityTest(unittest.TestCase):
    def test_every_host_method_has_cli(self):
        src = Path(host.__file__).read_text(encoding="utf-8")
        methods = set(re.findall(r'method == "([a-z.]+)"', src)) | set(re.findall(r'^\s+"([a-z]+\.[a-z]+)": lambda', src, re.M))
        missing = sorted(m for m in methods if m not in PARITY)
        self.assertEqual(missing, [], f"Metody HUB bez odpowiednika CLI: {missing}")

    def test_cli_commands_exist(self):
        p = build_parser()
        groups = p._subparsers._group_actions[0].choices
        for m, cmd in PARITY.items():
            parts = cmd.split()[1:]
            if parts[0].startswith("--"):
                continue
            self.assertIn(parts[0], groups, (m, cmd))
            if len(parts) > 1:
                sub = groups[parts[0]]._subparsers._group_actions[0].choices
                self.assertIn(parts[1], sub, (m, cmd))


class ExportTest(unittest.TestCase):
    def test_graph_formats(self):
        g = {"nodes": [{"id": "a", "stopień": 1}, {"id": "b&c", "stopień": 1}], "edges": [{"od": "a", "relacja": "ma", "do": "b&c"}]}
        self.assertIn("b&amp;c", graph_export(g, "graphml"))
        self.assertIn('"a" -> "b&c"', graph_export(g, "dot"))
        self.assertIn("├", graph_export(g, "tree").replace("└", "├"))

    def test_sources(self):
        self.assertGreater(len(sources(limit=0)), 100)
        self.assertTrue(any(r["w_akita"] == "dnstwist" for r in sources("dnstwist", repos=True)))


class TuiTest(unittest.TestCase):
    def test_tui_palette_and_task(self):
        try:
            import textual  # noqa: F401
        except ImportError:
            self.skipTest("brak textual")
        import asyncio
        from akita.tui import build_app
        home = tempfile.mkdtemp(prefix="akita-tui-")
        old = os.environ.get("AKITA_HOME")
        os.environ["AKITA_HOME"] = home
        e = Engine()
        e.new_case("TUI test")
        e.close()
        self.addCleanup(lambda: (os.environ.__setitem__("AKITA_HOME", old) if old else os.environ.pop("AKITA_HOME", None),
                                 shutil.rmtree(home, ignore_errors=True)))

        async def go():
            app = build_app()
            async with app.run_test(size=(140, 40)) as pilot:
                await pilot.pause(0.3)
                await pilot.press("ctrl+k")
                for ch in "example.com":
                    await pilot.press(ch)
                await pilot.press("enter")
                await pilot.pause(0.3)
                n = app.query_one("#sugg").row_count
                await pilot.press("ctrl+k")
                for ch in "zadanie Z TUI":
                    await pilot.press(ch)
                await pilot.press("enter")
                await pilot.pause(0.3)
                return n, str(app.query_one("#msg").render())
        n, m = asyncio.run(go())
        self.assertGreaterEqual(n, 4)
        self.assertIn("Dodano", m)


if __name__ == "__main__":
    unittest.main()
