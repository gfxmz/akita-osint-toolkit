import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from akita import runner
from akita.core import AkitaError, Engine, Paths

FAKE = {
    "tools": {
        "echo": {
            "title": "Test echo",
            "group": "Test",
            "params": [
                {"name": "words", "kind": "list", "pattern": "^[a-z]{1,10}$", "required": True},
                {"name": "linie", "kind": "lines", "pattern": "^[a-z@_]{1,20}$"},
                {"name": "mode", "choices": ["a", "b"], "default": "a"},
                {"name": "flag", "kind": "flag"},
                {"name": "since", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
                {"name": "plik", "kind": "file", "ext": [".csv"]}
            ],
            "argv": ["{python}", "-c",
                     "import sys,json,os,pathlib;pathlib.Path(os.environ['AKITA_RUN_DIR'],'result.txt').write_text(json.dumps(sys.argv[1:]));print(json.dumps(sys.argv[1:]))",
                     "{words}", "--mode", "{mode}", {"if": "flag", "args": ["--flag"]}, {"if": "since", "args": ["--since", "{since}"]},
                     {"if": "linie", "args": ["--plik", "{linie}"]}, {"if": "plik", "args": ["--folder", "{plik.dir}"]}],
            "secret_group": "akita-test",
            "secrets": [{"name": "TOKEN", "required": False}],
            "timeout": 30
        },
        "spioch": {
            "title": "Sleeper", "group": "Test", "params": [],
            "argv": ["{python}", "-c", "import time;time.sleep(30)"], "timeout": 2
        }
    }
}


class RunnerV2(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AKITA_HOME"] = self.tmp.name
        Path(self.tmp.name, "user_tools.json").write_text(json.dumps(FAKE), encoding="utf-8")
        self.eng = Engine(Paths.resolve())
        self.eng.new_case("Runner")

    def tearDown(self):
        self.eng.close()
        os.environ.pop("AKITA_HOME", None)
        self.tmp.cleanup()

    def test_params_and_argv(self):
        csv = Path(self.tmp.name, "dane.csv")
        csv.write_text("DOI\n10.1/x\n", encoding="utf-8")
        r = runner.run_tool(self.eng, "echo", {"words": "ala, ma kota", "linie": "@channel_a\nchannel_b", "flag": "yes",
                                                "plik": str(csv)})
        self.assertEqual(r["status"], "done", r.get("stderr"))
        argv = json.loads(r["stdout"])
        self.assertEqual(argv[:5], ["ala", "ma", "kota", "--mode", "a"])
        self.assertIn("--flag", argv)
        self.assertNotIn("--since", argv)
        lines_file = argv[argv.index("--plik") + 1]
        self.assertEqual(Path(lines_file).read_text(encoding="utf-8"), "@channel_a\nchannel_b\n")
        self.assertTrue(Path(argv[argv.index("--folder") + 1], "dane.csv").exists())
        self.assertGreaterEqual(r["files"], 3)
        self.assertTrue(self.eng.log_verify()["ok"])
        self.assertTrue(self.eng.verify_evidence()["ok"])

    def test_validation(self):
        bad = [{"words": "Ala"}, {"words": "ok", "mode": "c"}, {"words": "ok", "since": "2026-1-1"},
               {"words": "ok", "linie": "x;rm -rf"}, {}, {"words": "ok", "plik": __file__}]
        for vals in bad:
            with self.subTest(vals=vals), self.assertRaises(AkitaError):
                runner.prepare(self.eng, "echo", vals)
        with self.assertRaises(AkitaError):
            runner.prepare(self.eng, "nie-ma", {})

    def test_timeout_kills(self):
        r = runner.run_tool(self.eng, "spioch", {})
        self.assertEqual(r["status"], "timeout")
        self.assertLess(r["seconds"], 15)

    def test_worker_and_stale_detection(self):
        job = runner.prepare(self.eng, "echo", {"words": "abc"})
        self.assertEqual(runner._worker(job["id"]), 0)
        self.assertEqual(runner.job_status(job["id"])["status"], "done")
        job2 = runner.prepare(self.eng, "echo", {"words": "abc"})
        job2.update(status="running", worker_pid=999999)
        runner._save_job(job2)
        self.assertEqual(runner.job_status(job2["id"])["status"], "failed")
        self.assertEqual(len(runner.list_jobs("runner")), 2)

    def test_registry_contains_user_scrapers(self):
        os.environ.pop("AKITA_HOME")
        try:
            ids = {t["id"] for t in runner.list_tools()}
        finally:
            os.environ["AKITA_HOME"] = self.tmp.name
        for t in ("nitter", "telegram-fetch", "telegram-crawl", "telegram-network", "slr-oa", "slr-metadata", "slr-snowball"):
            self.assertIn(t, ids)
        for t in json.loads(runner.BUILTIN.read_text(encoding="utf-8"))["tools"].values():
            if t.get("source"):
                self.assertRegex(t["source"]["commit"], r"^[0-9a-f]{40}$")


@unittest.skipUnless(os.name == "nt", "Credential Manager is Windows-only")
class SecretsTest(unittest.TestCase):
    def test_roundtrip(self):
        from akita import secrets
        secrets.set_secret("akita-test", "TOKEN", "żółć-123")
        try:
            self.assertEqual(secrets.get_secret("akita-test", "TOKEN"), "żółć-123")
            self.assertIn({"group": "akita-test", "name": "TOKEN"}, secrets.list_secrets())
        finally:
            self.assertTrue(secrets.delete_secret("akita-test", "TOKEN")["deleted"])
        self.assertIsNone(secrets.get_secret("akita-test", "TOKEN"))
        with self.assertRaises(AkitaError):
            secrets.set_secret("bad group", "X", "v")


if __name__ == "__main__":
    unittest.main()
