import base64
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]


def frame(obj):
    b = json.dumps(obj).encode("utf-8")
    return struct.pack("=I", len(b)) + b


def unframe(data):
    out, i = [], 0
    while i < len(data):
        (n,) = struct.unpack("=I", data[i:i + 4])
        out.append(json.loads(data[i + 4:i + 4 + n].decode("utf-8")))
        i += 4 + n
    return out


class HostRunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {**os.environ, "AKITA_HOME": self.tmp.name, "PYTHONPATH": str(ENGINE)}

    def tearDown(self):
        self.tmp.cleanup()

    def host(self, *msgs):
        p = subprocess.run([sys.executable, "-m", "akita.host"], input=b"".join(frame(m) for m in msgs),
                           capture_output=True, env=self.env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr.decode())
        return unframe(p.stdout)

    def test_protocol_full_flow(self):
        data = base64.b64encode(b"<html>evidence</html>").decode()
        r = self.host(
            {"id": 1, "method": "ping"},
            {"id": 2, "method": "case.new", "params": {"title": "Test case"}},
            {"id": 3, "method": "evidence.add", "params": {"name": "page.html", "source": "https://example.org", "data_b64": data}},
            {"id": 4, "method": "note.new", "params": {"title": "Hypotheses"}},
            {"id": 5, "method": "note.write", "params": {"rel": "Hypotheses.md", "text": "# H1\n[[Other]]\n"}},
            {"id": 6, "method": "note.read", "params": {"rel": "Hypotheses.md"}},
            {"id": 7, "method": "note.read", "params": {"rel": "../../akita.db"}},
            {"id": 8, "method": "tool.run", "params": {"tool": "dns", "input": {"value": "localhost"}}},
            {"id": 9, "method": "tool.run", "params": {"tool": "dns", "input": {"value": "a;calc"}}},
            {"id": 10, "method": "tool.run", "params": {"tool": "no-such-tool", "input": {"value": "x"}}},
            {"id": 11, "method": "cli.exec", "params": {"line": "log verify"}},
            {"id": 12, "method": "cli.exec", "params": {"line": "shell"}},
            {"id": 13, "method": "log.verify"},
            {"id": 14, "method": "bogus"},
        )
        by = {m["id"]: m for m in r}
        self.assertTrue(by[1]["ok"])
        self.assertEqual(by[2]["result"]["slug"], "test-case")
        self.assertEqual(by[3]["result"]["original_name"] if "original_name" in by[3]["result"] else by[3]["result"]["name"], "page.html")
        self.assertEqual(by[4]["result"]["rel"], "Hypotheses.md")
        self.assertEqual(by[6]["result"]["text"], "# H1\n[[Other]]\n")
        self.assertFalse(by[7]["ok"])
        self.assertTrue(by[8]["ok"])
        self.assertEqual(by[8]["result"]["exit"], 0)
        self.assertIn("127.0.0.1", by[8]["result"]["stdout"])
        self.assertFalse(by[9]["ok"])
        self.assertFalse(by[10]["ok"])
        self.assertIn("OK", by[11]["result"]["stdout"])
        self.assertEqual(by[12]["result"]["code"], 1)
        self.assertTrue(by[13]["result"]["ok"])
        self.assertFalse(by[14]["ok"])

    def test_eof_exits_cleanly(self):
        self.assertEqual(self.host(), [])

    def test_extension_build(self):
        p = subprocess.run([sys.executable, str(ENGINE.parent / "tools" / "build_xpi.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
