import http.server
import json
import os
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from akita import runner
from akita.core import AkitaError, Engine, Paths

ENGINE = Path(__file__).resolve().parents[1]


class _Http(http.server.BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.send_header("X-Akita-Test", self.headers.get("Host", ""))
        self.end_headers()

    def log_message(self, *a):
        pass


class FakeSocks:
    """SOCKS5 without authentication: records the requested host name and connects to a local HTTP server."""

    def __init__(self, target_port):
        self.seen = []
        self.target = target_port
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(5)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.safe, args=(c,), daemon=True).start()

    def safe(self, c):
        try:
            self.handle(c)
        except (OSError, IndexError):  # availability probes (connect + close) from akita.net
            pass
        finally:
            c.close()

    def stop(self):
        self.srv.close()

    def handle(self, c):
        if not c.recv(3):
            return
        c.sendall(b"\x05\x00")
        hdr = c.recv(4)
        n = c.recv(1)[0]
        host = c.recv(n).decode()
        c.recv(2)
        self.seen.append(host)
        up = socket.create_connection(("127.0.0.1", self.target))
        c.sendall(b"\x05\x00\x00\x01\x7f\x00\x00\x01\x00\x00")

        def pipe(a, b):
            try:
                while (d := a.recv(65536)):
                    b.sendall(d)
            except OSError:
                pass
            finally:
                for x in (a, b):
                    try:
                        x.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
        threading.Thread(target=pipe, args=(c, up), daemon=True).start()
        pipe(up, c)


class IsolationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["AKITA_HOME"] = self.tmp.name
        self.eng = Engine(Paths.resolve())
        self.eng.new_case("Isolation")

    def tearDown(self):
        self.eng.close()
        os.environ.pop("AKITA_HOME", None)
        self.tmp.cleanup()

    def test_socks_route_remote_dns(self):
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Http)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        socks = FakeSocks(httpd.server_address[1])
        Path(self.tmp.name, "settings.json").write_text(
            json.dumps({"routes": {"tor": f"socks5h://127.0.0.1:{socks.port}"}}), encoding="utf-8")
        try:
            r = runner.run_tool(self.eng, "headers", {"url": "http://does-not-exist.onion.akita:8080/x"}, route="tor")
        finally:
            httpd.shutdown()
            httpd.server_close()
            socks.stop()
        self.assertEqual(r["status"], "done", r["stderr"])
        self.assertIn("does-not-exist.onion.akita", socks.seen)  # name resolved by the proxy, not locally
        self.assertIn("X-Akita-Test", r["stdout"])
        man = json.loads(Path(r["out"], "_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(man["route"], "tor")

    def test_route_rules(self):
        with self.assertRaises(AkitaError):
            runner.prepare(self.eng, "dns", {"host": "example.com"}, route="tor")
        with self.assertRaises(AkitaError):
            runner.prepare(self.eng, "headers", {"url": "example.com"}, route="proxy")  # not configured
        Path(self.tmp.name, "settings.json").write_text(json.dumps({"routes": {"tor": "socks5h://127.0.0.1:1"}}),
                                                          encoding="utf-8")
        with self.assertRaises(AkitaError):
            runner.prepare(self.eng, "headers", {"url": "example.com"}, route="tor")  # Tor not responding
        self.assertEqual(list(Path(self.tmp.name, "runs", "isolation").iterdir()), [])  # cleaned up

    @unittest.skipUnless(os.name == "nt", "Job Object is Windows-only")
    def test_job_object_kills_grandchildren(self):
        marker = Path(self.tmp.name, "pid.txt")
        code = ("import subprocess,sys,time,pathlib;"
                "c=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);"
                f"pathlib.Path(r'{marker}').write_text(str(c.pid));time.sleep(60)")
        Path(self.tmp.name, "user_tools.json").write_text(json.dumps({"tools": {"grandchild": {
            "title": "grandchild", "params": [], "argv": ["{python}", "-c", code], "timeout": 3}}}), encoding="utf-8")
        r = runner.run_tool(self.eng, "grandchild", {})
        self.assertEqual(r["status"], "timeout")
        self.assertTrue(r["sandbox"]["job_object"])
        time.sleep(0.5)
        self.assertFalse(runner._alive(int(marker.read_text())), "the grandchild process survived")

    @unittest.skipUnless(os.name == "nt", "Job Object is Windows-only")
    def test_memory_limit(self):
        Path(self.tmp.name, "user_tools.json").write_text(json.dumps({"tools": {"memory": {
            "title": "memory", "params": [], "limits": {"memory_mb": 64},
            "argv": ["{python}", "-c", "x=bytearray(400*1024*1024);print('survived')"], "timeout": 30}}}), encoding="utf-8")
        r = runner.run_tool(self.eng, "memory", {})
        self.assertNotEqual(r["exit"], 0)
        self.assertNotIn("survived", r["stdout"])


if __name__ == "__main__":
    unittest.main()
