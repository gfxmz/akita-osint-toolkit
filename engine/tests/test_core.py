import os
import sqlite3
import stat
import tempfile
import unittest
from pathlib import Path

from akita.core import AkitaError, Engine, Paths


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        os.environ.pop("AKITA_NOTES", None)
        self.eng = Engine(Paths(self.home), actor="tester")

    def tearDown(self):
        self.eng.close()
        for p in self.home.rglob("*"):
            if p.is_file():
                os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        self.tmp.cleanup()


class CaseTests(Base):
    def test_new_case_sets_active_and_unique_slug(self):
        a = self.eng.new_case("Klon redakcji Łódź")
        b = self.eng.new_case("Klon redakcji Łódź")
        self.assertEqual(a["slug"], "klon-redakcji-lodz")
        self.assertEqual(b["slug"], "klon-redakcji-lodz-2")
        self.assertEqual(self.eng.current_case(), b["slug"])

    def test_no_case_raises(self):
        with self.assertRaises(AkitaError):
            self.eng.current_case()


class LogTests(Base):
    def test_chain_verifies(self):
        self.eng.new_case("A")
        self.eng.journal("krok 1")
        r = self.eng.log_verify()
        self.assertTrue(r["ok"])
        self.assertGreaterEqual(r["entries"], 2)

    def test_update_and_delete_blocked_by_trigger(self):
        self.eng.new_case("A")
        with self.assertRaises(sqlite3.DatabaseError):
            self.eng.db.execute("UPDATE log SET action='x'")
        with self.assertRaises(sqlite3.DatabaseError):
            self.eng.db.execute("DELETE FROM log")

    def test_tampering_detected(self):
        self.eng.new_case("A")
        self.eng.journal("krok")
        self.eng.db.execute("DROP TRIGGER log_no_update")
        self.eng.db.execute("UPDATE log SET params='{}' WHERE seq=1")
        self.eng.db.commit()
        r = self.eng.log_verify()
        self.assertFalse(r["ok"])
        self.assertEqual(r["problems"][0]["seq"], 1)


class EvidenceTests(Base):
    def test_add_dedup_verify(self):
        self.eng.new_case("A")
        f = Path(self.tmp.name) / "zrzut.txt"
        f.write_bytes(b"evidence")
        r1 = self.eng.add_evidence(f, source="https://example.pl")
        r2 = self.eng.add_evidence(f)
        self.assertFalse(r1["duplicate"])
        self.assertTrue(r2["duplicate"])
        self.assertEqual(len(self.eng.list_evidence()), 1)
        self.assertTrue(self.eng.verify_evidence()["ok"])
        blob = Path(r1["path"])
        os.chmod(blob, stat.S_IWRITE | stat.S_IREAD)
        blob.write_bytes(b"zmienione")
        self.assertFalse(self.eng.verify_evidence()["ok"])

    def test_missing_file(self):
        self.eng.new_case("A")
        with self.assertRaises(AkitaError):
            self.eng.add_evidence(Path(self.tmp.name) / "brak.bin")


class NoteTests(Base):
    def test_journal_appends_and_logs_hash(self):
        self.eng.new_case("A")
        self.eng.journal("pierwszy")
        r = self.eng.journal("drugi")
        text = Path(r["file"]).read_text(encoding="utf-8")
        self.assertIn("pierwszy", text)
        self.assertIn("drugi", text)
        self.assertEqual(text.count("type: journal"), 1)
        last = self.eng.log_entries()[-1]
        self.assertEqual(last["action"], "note.journal")
        self.assertEqual(last["result_sha"], r["sha256"])

    def test_note_name_cannot_escape(self):
        self.eng.new_case("A")
        r = self.eng.new_note("../../poza")
        base = (self.home / "notes" / "a").resolve()
        self.assertIn(base, Path(r["file"]).resolve().parents)

    def test_duplicate_note(self):
        self.eng.new_case("A")
        self.eng.new_note("Hipotezy")
        with self.assertRaises(AkitaError):
            self.eng.new_note("Hipotezy")


if __name__ == "__main__":
    unittest.main()
