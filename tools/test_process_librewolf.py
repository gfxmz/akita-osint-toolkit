"""Test nowego interfejsu (Tablica, etapy, Ctrl+K) w prawdziwym LibreWolf, osobny profil headless.
Tworzy sprawę demonstracyjną „Demo tablicy”, zapisuje zrzuty do dist/ui/ i przywraca poprzednią aktywną sprawę.
Uruchom: python tools/test_process_librewolf.py"""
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
    if "demo-tablicy" in cases:
        akita("case", "use", "demo-tablicy")
    else:
        akita("case", "new", "Demo tablicy")
        akita("plan", "set", "--pytanie", "Kto stoi za domeną example.com?", "--pytanie", "Od kiedy domena działa?",
              "--zakres", "domena example.com i powiązana infrastruktura", "--ograniczenia", "tylko źródła publiczne, bez logowania na konta")
        akita("plan", "hipoteza", "Domena jest zarządzana przez IANA")
        akita("task", "add", "Ustalić rejestratora domeny", "--tool", "rdap", "-p", "trop=example.com")
        akita("task", "add", "Sprawdzić archiwalne wersje strony", "--stage", "rozpoznanie")
        t = akita("task", "add", "Zebrać nagłówki HTTP", "--tool", "headers", "-p", "url=https://example.com", "--stage", "zbieranie")
        akita("task", "done", t["id"], "--result", "serwer: ECS, brak HSTS")
        akita("triage", "add", "https://example.com/", "--label", "Strona główna example.com")
        akita("triage", "add", "https://web.archive.org/web/2002/example.com", "--label", "Archiwum 2002")
        tri = akita("triage", "list")
        akita("triage", "collect", tri[0]["id"], "Istotne dla pytania 1; publiczne; bez danych osobowych")
        f = Path(tempfile.gettempdir()) / "naglowki-example.txt"
        f.write_text("HTTP/1.1 200 OK\nServer: ECS\n", encoding="utf-8")
        ev = akita("evidence", "add", str(f), "--source", "https://example.com")
        akita("verify", "set", ev["sha256"][:12], "--source", "B", "--info", "2", "--content", "zgodne z RDAP", "--verdict", "zweryfikowany")
        f2 = Path(tempfile.gettempdir()) / "zrzut-archiwum.txt"
        f2.write_text("archiwum 2002", encoding="utf-8")
        akita("evidence", "add", str(f2), "--source", "https://web.archive.org/")
        akita("pin", "add", "domena", "example.com", "--ref", "https://example.com")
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
        print("start:", home); ok &= home["tab"] == "moduly" and home["groups"] >= 5 and home["side"][0] == "Tablica"
        m.shot(str(OUT / "00_moduly.png"))
        m.go(base + "#tablica"); time.sleep(3)
        st = m.js("return {tab: document.querySelector('.tab.on')?.id, cols: document.querySelectorAll('#boardCols .col').length,"
                  " tasks: document.querySelectorAll('#boardCols .task').length, pins: document.querySelectorAll('#boardPins .pin').length,"
                  " stages: document.querySelectorAll('nav.stagenav button[data-stage]').length, cur: document.querySelector('nav.stagenav button.cur')?.textContent,"
                  " warn: document.querySelectorAll('#boardWarn .warn').length}")
        print("tablica:", st)
        ok &= st["tab"] == "tablica" and st["cols"] == 3 and st["tasks"] >= 3 and st["pins"] >= 2 and st["stages"] == 8
        m.shot(str(OUT / "01_tablica.png"))
        for i, tab in enumerate(["plan", "rozpoznanie", "ocena", "weryfikacja", "raport"], 2):
            m.go(base + "#" + tab); time.sleep(2.5)
            nt = m.js(f"return document.querySelectorAll('#{tab} .stagetools .stool').length")
            print(f"narzędzia etapu {tab}:", nt); ok &= nt >= 1
            if tab == "rozpoznanie":
                m.keys("#reconIn", "example.com"); m.click("#reconBtn"); time.sleep(2)
                n = m.js("return document.querySelectorAll('#reconOut .sug').length"); print("podpowiedzi:", n); ok &= n >= 4
            if tab == "weryfikacja":
                m.js("document.querySelectorAll('#verifyList details').forEach(d => d.open = true)")
                n = m.js("return document.querySelectorAll('#verifyList details').length"); print("karty:", n); ok &= n >= 2
            if tab == "plan":
                q = m.js("return document.getElementById('planQ').value"); print("plan:", q.splitlines()); ok &= "example.com" in q
            if tab == "ocena":
                n = m.js("return document.querySelectorAll('#triagePending .tri').length"); print("do oceny:", n); ok &= n >= 1
            m.shot(str(OUT / f"0{i}_{tab}.png"))
        m.go(base + "#tablica"); time.sleep(2.5)
        m.cmd("WebDriver:PerformActions", {"actions": [{"type": "key", "id": "kb", "actions": [
            {"type": "keyDown", "value": "\ue009"}, {"type": "keyDown", "value": "k"}, {"type": "keyUp", "value": "k"}, {"type": "keyUp", "value": "\ue009"}]}]})
        time.sleep(0.8)
        m.keys("#palIn", "test@example.com\ue007"); time.sleep(2)
        pal = m.js("return {open: document.getElementById('palette').open, n: document.querySelectorAll('#palOut .sug').length}")
        print("paleta:", pal); ok &= pal["open"] and pal["n"] >= 2
        m.shot(str(OUT / "07_paleta.png"))
    finally:
        p.kill(); time.sleep(1); shutil.rmtree(prof, ignore_errors=True)
        if prev and prev != "demo-tablicy":
            akita("case", "use", prev)
    print("WYNIK:", "OK" if ok else "BŁĄD")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
