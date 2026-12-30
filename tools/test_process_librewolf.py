"""Test of the process UI (Board, stages, Ctrl+K) in a real LibreWolf, separate headless profile.
Creates the demo case "Board demo", saves screenshots to dist/ui/ and restores the previously active case.
Run: python tools/test_process_librewolf.py"""
import glob, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from marionette import Marionette

ROOT = Path(__file__).resolve().parents[1]
UUID = "a1c1a000-0000-4000-8000-00000000a417"
LW = r"C:\Program Files\LibreWolf\librewolf.exe"
OUT = ROOT / "dist" / "ui"


def akita(*a: str) -> dict | list | str:
    r = subprocess.run([sys.executable, "-m", "akita.cli", "--json", *a], capture_output=True, text=True, encoding="utf-8", cwd=ROOT / "engine")
    if r.returncode:
        raise RuntimeError(r.stderr)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return r.stdout


def seed() -> str | None:
    prev = next((c["slug"] for c in akita("case", "list") if c.get("active")), None)
    cases = {c["slug"] for c in akita("case", "list")}
    if "board-demo" in cases:
        akita("case", "use", "board-demo")
    else:
        akita("case", "new", "Board demo")
        akita("plan", "set", "--question", "Who is behind the domain example.com?", "--question", "Since when has the domain been active?",
              "--scope", "domain example.com and related infrastructure", "--limits", "public sources only, no logging into accounts")
        akita("plan", "hypothesis", "The domain is managed by IANA")
        akita("task", "add", "Identify the domain registrar", "--tool", "rdap", "-p", "domain=example.com")
        akita("task", "add", "Check archived versions of the page", "--stage", "recon")
        t = akita("task", "add", "Collect HTTP headers", "--tool", "headers", "-p", "url=https://example.com", "--stage", "collection")
        akita("task", "done", t["id"], "--result", "server: ECS, no HSTS")
        akita("triage", "add", "https://example.com/", "--label", "example.com home page")
        akita("triage", "add", "https://web.archive.org/web/2002/example.com", "--label", "Archive 2002")
        tri = akita("triage", "list")
        akita("triage", "collect", tri[0]["id"], "Relevant to question 1; public; no personal data")
        f = Path(tempfile.gettempdir()) / "headers-example.txt"
        f.write_text("HTTP/1.1 200 OK\nServer: ECS\n", encoding="utf-8")
        ev = akita("evidence", "add", str(f), "--source", "https://example.com")
        akita("verify", "set", ev["sha256"][:12], "--source", "B", "--info", "2", "--content", "consistent with RDAP", "--verdict", "verified")
        f2 = Path(tempfile.gettempdir()) / "archive-capture.txt"
        f2.write_text("archive 2002", encoding="utf-8")
        akita("evidence", "add", str(f2), "--source", "https://web.archive.org/")
        akita("pin", "add", "domain", "example.com", "--ref", "https://example.com")
        akita("pin", "add", "ip", "93.184.215.14", "--ref", "AS15133")
    return prev


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    prev = seed()
    xpi = sorted(glob.glob(str(ROOT / "dist" / "akita-hub-*.xpi")), key=os.path.getmtime)[-1]
    prof = Path(tempfile.mkdtemp(prefix="akita-lw-"))
    (prof / "extensions").mkdir()
    shutil.copy(xpi, prof / "extensions" / "hub@akita-cat.xpi")
    (prof / "user.js").write_text("\n".join([
        'user_pref("xpinstall.signatures.required", false);', 'user_pref("extensions.autoDisableScopes", 0);',
        'user_pref("extensions.enabledScopes", 15);', 'user_pref("marionette.port", 2829);',
        f'user_pref("extensions.webextensions.uuids", "{{\\"hub@akita-cat\\":\\"{UUID}\\"}}");',
        'user_pref("browser.shell.checkDefaultBrowser", false);']), encoding="ascii")
    p = subprocess.Popen([LW, "-no-remote", "-profile", str(prof), "--marionette", "--headless", "--window-size", "1600,1000"])
    ok = True
    try:
        m = Marionette(port=2829)
        base = f"moz-extension://{UUID}/hub.html"
        m.go(base); time.sleep(4)
        home = m.js("return {tab: document.querySelector('.tab.on')?.id, groups: document.querySelectorAll('#modGroups .mgroup').length,"
                    " side: [...document.querySelectorAll('#sidenav button')].map(b => b.textContent)}")
        print("start:", home); ok &= home["tab"] == "modules" and home["groups"] >= 5 and home["side"][0] == "Board"
        m.shot(str(OUT / "00_modules.png"))
        m.go(base + "#board"); time.sleep(3)
        st = m.js("return {tab: document.querySelector('.tab.on')?.id, cols: document.querySelectorAll('#boardCols .col').length,"
                  " tasks: document.querySelectorAll('#boardCols .task').length, pins: document.querySelectorAll('#boardPins .pin').length,"
                  " stages: document.querySelectorAll('nav.stagenav button[data-stage]').length, cur: document.querySelector('nav.stagenav button.cur')?.textContent,"
                  " warn: document.querySelectorAll('#boardWarn .warn').length}")
        print("board:", st)
        ok &= st["tab"] == "board" and st["cols"] == 3 and st["tasks"] >= 3 and st["pins"] >= 2 and st["stages"] == 8
        m.shot(str(OUT / "01_board.png"))
        for i, tab in enumerate(["plan", "recon", "triage", "verification", "report"], 2):
            m.go(base + "#" + tab); time.sleep(2.5)
            nt = m.js(f"return document.querySelectorAll('#{tab} .stagetools .stool').length")
            print(f"stage tools {tab}:", nt); ok &= nt >= 1
            if tab == "recon":
                m.keys("#reconIn", "example.com"); m.click("#reconBtn"); time.sleep(2)
                n = m.js("return document.querySelectorAll('#reconOut .sug').length"); print("suggestions:", n); ok &= n >= 4
            if tab == "verification":
                m.js("document.querySelectorAll('#verifyList details').forEach(d => d.open = true)")
                n = m.js("return document.querySelectorAll('#verifyList details').length"); print("cards:", n); ok &= n >= 2
            if tab == "plan":
                q = m.js("return document.getElementById('planQ').value"); print("plan:", q.splitlines()); ok &= "example.com" in q
            if tab == "triage":
                n = m.js("return document.querySelectorAll('#triagePending .tri').length"); print("pending:", n); ok &= n >= 1
            m.shot(str(OUT / f"0{i}_{tab}.png"))
        m.go(base + "#board"); time.sleep(2.5)
        m.cmd("WebDriver:PerformActions", {"actions": [{"type": "key", "id": "kb", "actions": [
            {"type": "keyDown", "value": "\ue009"}, {"type": "keyDown", "value": "k"}, {"type": "keyUp", "value": "k"}, {"type": "keyUp", "value": "\ue009"}]}]})
        time.sleep(0.8)
        m.keys("#palIn", "test@example.com\ue007"); time.sleep(2)
        pal = m.js("return {open: document.getElementById('palette').open, n: document.querySelectorAll('#palOut .sug').length}")
        print("palette:", pal); ok &= pal["open"] and pal["n"] >= 2
        m.shot(str(OUT / "07_palette.png"))
        m.js("document.getElementById('palette').close()")
        # Documentation tab (DOCUMENTATION_PLAN.md §6.1)
        m.go(base + "#docs/process/triage"); time.sleep(2.5)
        d = m.js("return {tab: document.querySelector('.tab.on')?.id, h1: document.querySelector('#docs .doccontent h1')?.textContent,"
                 " tree: document.querySelectorAll('#docs .doctree a').length, tables: document.querySelectorAll('#docs .doccontent table').length,"
                 " side: [...document.querySelectorAll('#sidenav button')].map(b => b.textContent)}")
        print("docs:", {k: v for k, v in d.items() if k != "side"})
        ok &= d["tab"] == "docs" and "Triage" in (d["h1"] or "") and d["tree"] > 50 and d["tables"] >= 1 and d["side"][1] == "Documentation"
        m.keys("#docs .docsearch", "LogVault"); time.sleep(1)
        n = m.js("return document.querySelectorAll('#docs .dres').length"); print("docs search:", n); ok &= n >= 3
        m.shot(str(OUT / "08_docs.png"))
        m.js("document.querySelector('#docs .dres').click()"); time.sleep(1.5)
        h = m.js("return location.hash"); print("docs result:", h); ok &= h.startswith("#docs/")
        m.go(base + "#triage"); time.sleep(2.5)
        m.js("document.querySelector('#triage h2 .help').click()"); time.sleep(1.5)
        h = m.js("return [location.hash, document.querySelector('.tab.on')?.id]"); print("? on stage:", h)
        ok &= h[0] == "#docs/process/triage" and h[1] == "docs"
    finally:
        p.kill(); time.sleep(1); shutil.rmtree(prof, ignore_errors=True)
        if prev and prev != "board-demo":
            akita("case", "use", prev)
    print("RESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
