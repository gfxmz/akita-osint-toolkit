"""Minimalny klient Marionette (protokół zdalnego sterowania Firefox/LibreWolf) do testów HUB w osobnym profilu."""
from __future__ import annotations

import base64
import json
import socket
import time


class Marionette:
    def __init__(self, host: str = "127.0.0.1", port: int = 2828, wait: float = 60):
        end = time.time() + wait
        while True:
            try:
                self.s = socket.create_connection((host, port), timeout=60)
                break
            except OSError:
                if time.time() > end:
                    raise
                time.sleep(1)
        self.buf = b""
        self.id = 0
        self._read()  # powitanie
        self.cmd("WebDriver:NewSession", {"capabilities": {}})

    def _read(self):
        while b":" not in self.buf:
            self.buf += self.s.recv(65536)
        n, _, rest = self.buf.partition(b":")
        n = int(n)
        while len(rest) < n:
            rest += self.s.recv(65536)
        self.buf = rest[n:]
        return json.loads(rest[:n])

    def cmd(self, name: str, params: dict | None = None):
        self.id += 1
        msg = json.dumps([0, self.id, name, params or {}]).encode()
        self.s.sendall(str(len(msg)).encode() + b":" + msg)
        while True:
            r = self._read()
            if r[0] == 1 and r[1] == self.id:
                if r[2]:
                    raise RuntimeError(f"{name}: {r[2]}")
                return r[3]

    def go(self, url: str):
        return self.cmd("WebDriver:Navigate", {"url": url})

    def js(self, script: str, args: list | None = None, timeout_ms: int = 60000):
        self.cmd("WebDriver:SetTimeouts", {"script": timeout_ms})
        return self.cmd("WebDriver:ExecuteAsyncScript" if "arguments[arguments.length - 1]" in script else "WebDriver:ExecuteScript",
                        {"script": script, "args": args or []}).get("value")

    def shot(self, path: str):
        data = self.cmd("WebDriver:TakeScreenshot", {"full": False}).get("value")
        open(path, "wb").write(base64.b64decode(data))

    def keys(self, element_css: str, text: str):
        el = self.cmd("WebDriver:FindElement", {"using": "css selector", "value": element_css})["value"]
        eid = list(el.values())[0]
        self.cmd("WebDriver:ElementSendKeys", {"id": eid, "text": text})

    def click(self, css: str):
        el = self.cmd("WebDriver:FindElement", {"using": "css selector", "value": css})["value"]
        self.cmd("WebDriver:ElementClick", {"id": list(el.values())[0]})
