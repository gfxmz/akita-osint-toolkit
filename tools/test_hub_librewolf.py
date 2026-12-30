"""Hub test in a real LibreWolf (separate profile, the user profile is not touched): XPI install, Notebook (CodeMirror),
Ctrl+S saving, wikilinks. Run: python tools/test_hub_librewolf.py  (requires the installed engine and host)."""
import glob, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from marionette import Marionette

ROOT = Path(__file__).resolve().parents[1]
UUID = "a1c1a000-0000-4000-8000-00000000a417"
LW = r"C:\Program Files\LibreWolf\librewolf.exe"


def main() -> int:
    xpi = sorted(glob.glob(str(ROOT / "dist" / "akita-hub-*.xpi")), key=os.path.getmtime)[-1]
    prof = Path(tempfile.mkdtemp(prefix="akita-lw-"))
    (prof / "extensions").mkdir()
    shutil.copy(xpi, prof / "extensions" / "hub@akita-cat.xpi")
    (prof / "user.js").write_text("\n".join([
        'user_pref("xpinstall.signatures.required", false);', 'user_pref("extensions.autoDisableScopes", 0);',
        'user_pref("extensions.enabledScopes", 15);', 'user_pref("marionette.port", 2829);',
        f'user_pref("extensions.webextensions.uuids", "{{\\"hub@akita-cat\\":\\"{UUID}\\"}}");',
        'user_pref("browser.shell.checkDefaultBrowser", false);']), encoding="ascii")
    p = subprocess.Popen([LW, "-no-remote", "-profile", str(prof), "--marionette", "--headless", "--window-size", "1400,900"])
    ok = True
    try:
        m = Marionette(port=2829)
        base = f"moz-extension://{UUID}/hub.html"
        m.go(base + "#notebook"); time.sleep(3)
        info = m.js("return {engine: document.getElementById('engine').textContent, cm: !!document.querySelector('#noteEditor .cm-editor')}")
        print("HUB:", info); ok &= info["cm"] and info["engine"].startswith("engine")
        title = f"Test LibreWolf {time.strftime('%H%M%S')}"
        m.keys("#noteTitle", title); m.click("#noteNewBtn"); time.sleep(2)
        m.keys("#noteEditor .cm-content", "\n## Hypotheses\n\n- **A** and [[Sources]]\n"); time.sleep(0.5)
        st = m.js("return {dirty: !document.getElementById('noteSaveBtn').disabled, wiki: document.querySelectorAll('#noteEditor .cm-wikilink').length, h2: document.querySelector('#notePreview h2')?.textContent}")
        print("editing:", st); ok &= st["dirty"] and st["wiki"] == 1 and st["h2"] == "Hypotheses"
        m.cmd("WebDriver:PerformActions", {"actions": [{"type": "key", "id": "kb", "actions": [{"type": "keyDown", "value": "\ue009"}, {"type": "keyDown", "value": "s"}, {"type": "keyUp", "value": "s"}, {"type": "keyUp", "value": "\ue009"}]}]})
        time.sleep(1.5)
        saved = m.js("return document.getElementById('noteSaveBtn').disabled"); print("Ctrl+S:", saved); ok &= saved
        rel = m.js("return document.getElementById('noteRel').textContent")
        f = next(Path(os.environ["LOCALAPPDATA"], "AKITA", "notes").rglob(rel), None)
        body = f.read_text(encoding="utf-8") if f else ""
        print("file:", f); ok &= "[[Sources]]" in body and "## Hypotheses" in body
        m.shot(str(ROOT / "dist" / "test_hub_librewolf.png"))
    finally:
        p.kill(); time.sleep(1); shutil.rmtree(prof, ignore_errors=True)
    print("RESULT:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
