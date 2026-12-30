import json
import tempfile
import unittest
from pathlib import Path

from akita.core import AkitaError
from akita.preview import job_result, table_from_json


class PreviewTest(unittest.TestCase):
    def test_json_shapes(self):
        t = table_from_json({"domain": "x.pl", "http": 200, "names": ["a.x.pl", "b.x.pl", "c.x.pl", "d.x.pl", "e.x.pl"]})
        self.assertEqual(t["columns"], ["names"])
        self.assertEqual(t["total"], 5)
        self.assertEqual(t["summary"]["domain"], "x.pl")
        t = table_from_json({"host": "h", "records": {"A": ["1.1.1.1"], "AAAA": []}})
        self.assertEqual(t["columns"], ["pole", "wartość"])
        self.assertIn(["records.A", "1.1.1.1"], t["rows"])
        t = table_from_json({"argv": list("abcdefgh"), "files": [{"file": "a", "sha256": "1"}]})
        self.assertEqual(t["columns"], ["file", "sha256"])
        t = table_from_json([{"a": 1, "b": {"c": 2}}, {"a": 3, "d": None}])
        self.assertEqual(t["columns"], ["a", "b.c", "d"])
        self.assertEqual(t["rows"][1], ["3", "", ""])

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "dane.csv").write_text("DOI;Rok\n10.1/a;2020\n10.1/b;2021\n", encoding="utf-8-sig")
            (out / "posty.jsonl").write_text(json.dumps({"id": 1, "text": "ż"}) + "\n\nzly\n", encoding="utf-8")
            (out / "_manifest.json").write_text("{}", encoding="utf-8")
            (out / "_wejscie").mkdir()
            (out / "_wejscie" / "x.csv").write_text("a\n1\n", encoding="utf-8")
            r = job_result(out)
            self.assertEqual([f["rel"] for f in r["files"]], ["dane.csv", "posty.jsonl", "_manifest.json"])
            self.assertEqual(r["table"]["columns"], ["DOI", "Rok"])
            self.assertEqual(r["table"]["total"], 2)
            r = job_result(out, "posty.jsonl")
            self.assertEqual(r["table"]["rows"], [["1", "ż"]])
            self.assertEqual(r["table"]["summary"], {"błędne linie": 1})
            with self.assertRaises(AkitaError):
                job_result(out, "../../etc/passwd")


if __name__ == "__main__":
    unittest.main()
