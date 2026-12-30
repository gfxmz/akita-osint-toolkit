// AKITA HUB — tło. Jedyny most do silnika (native messaging: com.akita.engine).
import { collectPage, type PageReport } from "./pagelab";
import { isHostMessage, isRpcRequest, type ResultTable, type RpcReply, type Watch, type WatchMsg } from "./types";

const HOST = "com.akita.engine";

interface Pending { resolve: (v: unknown) => void; reject: (e: Error) => void; timer: ReturnType<typeof setTimeout> }
let port: browser.runtime.Port | null = null;
let seq = 0;
const pending = new Map<number, Pending>();

function connect(): browser.runtime.Port {
  const p = browser.runtime.connectNative(HOST);
  p.onMessage.addListener((msg: unknown) => {
    if (!isHostMessage(msg) || msg.id === null) return;
    const w = pending.get(msg.id);
    if (!w) return;
    pending.delete(msg.id);
    clearTimeout(w.timer);
    if (msg.ok) w.resolve(msg.result);
    else w.reject(new Error(msg.error ?? "błąd silnika"));
  });
  p.onDisconnect.addListener((pt) => {
    const err = pt.error?.message ?? "Silnik AKITA niedostępny. Uruchom: akita host install";
    for (const w of pending.values()) { clearTimeout(w.timer); w.reject(new Error(err)); }
    pending.clear();
    port = null;
  });
  return p;
}

function rpc(method: string, params: unknown = {}, timeoutMs = 120000): Promise<unknown> {
  port ??= connect();
  const id = ++seq;
  const pt = port;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`Przekroczono czas: ${method}`)); }, timeoutMs);
    pending.set(id, { resolve, reject, timer });
    pt.postMessage({ id, method, params });
  });
}

// Tylko strony własnego rozszerzenia mogą wywoływać silnik.
browser.runtime.onMessage.addListener((msg: unknown, sender: browser.runtime.MessageSender): Promise<RpcReply> | undefined => {
  const own = sender.id === browser.runtime.id && typeof sender.url === "string" &&
    sender.url.startsWith(browser.runtime.getURL(""));
  if (!own || !isRpcRequest(msg)) return undefined;
  return rpc(msg.method, msg.params ?? {}, msg.timeoutMs ?? 120000)
    .then((result): RpcReply => ({ ok: true, result }), (e: unknown): RpcReply => ({ ok: false, error: e instanceof Error ? e.message : String(e) }));
});

async function openHub(): Promise<void> {
  const url = browser.runtime.getURL("hub.html");
  const [tab] = await browser.tabs.query({ url });
  if (tab?.id !== undefined) {
    await browser.tabs.update(tab.id, { active: true });
    if (tab.windowId !== undefined) await browser.windows.update(tab.windowId, { focused: true });
  } else await browser.tabs.create({ url });
}
browser.action.onClicked.addListener(() => { void openHub(); });

// ------------------------------------------------------------ menu kontekstowe
browser.runtime.onInstalled.addListener(() => {
  void browser.contextMenus.removeAll().then(() => {
    browser.contextMenus.create({ id: "akita-shot", title: "AKITA: zrzut widoku jako dowód", contexts: ["page", "image", "link", "selection"] });
    browser.contextMenus.create({ id: "akita-page", title: "AKITA: PageLab — analiza strony", contexts: ["page", "action"] });
    browser.contextMenus.create({ id: "akita-html", title: "AKITA: zapisz HTML strony jako dowód", contexts: ["page"] });
    browser.contextMenus.create({ id: "akita-sel", title: "AKITA: zaznaczenie do dziennika", contexts: ["selection"] });
    browser.contextMenus.create({ id: "akita-trop", title: "AKITA: analizuj zaznaczenie (%s)", contexts: ["selection"] });
    browser.contextMenus.create({ id: "akita-link", title: "AKITA: prześledź link (LinkScope)", contexts: ["link"] });
    browser.contextMenus.create({ id: "akita-hub", title: "AKITA: otwórz HUB", contexts: ["page", "action"] });
  });
});

function b64(bytes: Uint8Array): string {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
const stamp = (): string => new Date().toISOString().replace(/[:.]/g, "-");
const hostOf = (u: string): string => { try { return new URL(u).hostname || "strona"; } catch { return "strona"; } };

/** Rozpoznaje rodzaj tropu w zaznaczeniu i dobiera narzędzie (jak „Szybkie sprawdzenie” w C.A.T.). */
function classify(raw: string): [string, Record<string, string>] {
  const s = raw.trim().replace(/\s+/g, " ").slice(0, 300);
  const one = s.replace(/\s/g, "");
  if (/^[^@\s]+@[\w.-]+\.[a-z]{2,}$/i.test(one)) return ["mailscope", { email: one }];
  if (/^(bc1[a-z0-9]{25,59}|[13][a-km-zA-HJ-NP-Z1-9]{25,34}|0x[0-9a-fA-F]{40})$/.test(one)) return ["chainlab", { adres: one }];
  if (/^-?\d{1,2}\.\d{3,}\s*[,; ]\s*-?\d{1,3}\.\d{3,}$/.test(s) || /\d+°/.test(s)) return ["geoconvert", { wspolrzedne: s }];
  if (/^(\d{1,3}\.){3}\d{1,3}$|^[0-9a-f:]{6,}$|^AS\d+$/i.test(one)) return ["ipscope", { trop: one }];
  if (/^https?:\/\//i.test(one)) return ["linkscope", { url: one }];
  if (/^\d{10}$/.test(one.replace(/-/g, "")) && !/^\+/.test(one) && s.replace(/\D/g, "").length === 10 && /^\d{3}-?\d{3}-?\d{2}-?\d{2}$/.test(one)) return ["registrypl", { nip: one.replace(/-/g, "") }];
  if (/^\+?[\d ()-]{7,20}$/.test(s)) return ["phonescope", { numer: s }];
  if (/^([a-z0-9-]+\.)+[a-z]{2,}$/i.test(one)) return ["ipscope", { trop: one.toLowerCase() }];
  if (/[\u0400-\u04FF]/.test(s)) return ["translit", { tekst: s }];
  return ["multisearch", { fraza: s }];
}

async function badge(text: string): Promise<void> {
  try {
    await browser.action.setBadgeText({ text });
    setTimeout(() => { void browser.action.setBadgeText({ text: "" }); }, 4000);
  } catch { /* brak paska akcji (np. okno prywatne) */ }
}

browser.contextMenus.onClicked.addListener(async (info, tab) => {
  try {
    if (info.menuItemId === "akita-hub") return void (await openHub());
    const url = tab?.url ?? info.pageUrl ?? "";
    if (info.menuItemId === "akita-shot") {
      const dataUrl = await browser.tabs.captureVisibleTab(tab?.windowId ?? browser.windows.WINDOW_ID_CURRENT, { format: "png" });
      await rpc("evidence.add", { name: `zrzut_${hostOf(url)}_${stamp()}.png`, source: url, data_b64: dataUrl.split(",")[1] ?? "" });
      await rpc("note.journal", { text: `Zrzut ekranu: ${url}` });
    } else if (info.menuItemId === "akita-html" && tab?.id !== undefined) {
      // typy @types/firefox-webext-browser deklarują func jako () => void, a wynik i tak trafia do r.result
      const grab = (() => "<!doctype html>\n" + document.documentElement.outerHTML) as unknown as () => void;
      const [r] = await browser.scripting.executeScript({ target: { tabId: tab.id }, func: grab });
      const html = typeof r?.result === "string" ? r.result : "";
      await rpc("evidence.add", { name: `strona_${hostOf(url)}_${stamp()}.html`, source: url, data_b64: b64(new TextEncoder().encode(html)) });
    } else if (info.menuItemId === "akita-page") {
      const t = tab?.id !== undefined && /^https?:/.test(tab.url ?? "") ? tab : (await browser.tabs.query({ active: true, lastFocusedWindow: true }))[0];
      if (t?.id === undefined || !/^https?:/.test(t.url ?? "")) throw new Error("PageLab działa na stronach http(s)");
      const [r] = await browser.scripting.executeScript({ target: { tabId: t.id }, func: collectPage as unknown as () => void });
      const rep = r?.result as PageReport | undefined;
      if (!rep) throw new Error("PageLab: brak wyniku ze strony");
      await browser.storage.local.set({ "pagelab:last": rep });
      const ev = (await rpc("evidence.add", { name: `pagelab_${hostOf(rep.url)}_${stamp()}.json`, source: rep.url,
        data_b64: b64(new TextEncoder().encode(JSON.stringify(rep, null, 2))) })) as { sha256: string };
      await rpc("note.journal", { text: `PageLab: ${rep.url} — ${rep.ids.length} identyfikatorów śledzących, ${rep.trackers.length} skryptów śledzących, ${rep.social.length} profili, ${rep.contacts.length} kontaktów (dowód ${ev.sha256.slice(0, 16)}…)` });
      const url = browser.runtime.getURL("hub.html#strona");
      const [hubTab] = await browser.tabs.query({ url: browser.runtime.getURL("hub.html") + "*" });
      if (hubTab?.id !== undefined) { await browser.tabs.update(hubTab.id, { active: true, url }); } else await browser.tabs.create({ url });
    } else if (info.menuItemId === "akita-trop") {
      const [tool, input] = classify(String(info.selectionText ?? ""));
      const job = (await rpc("tool.start", { tool, input })) as { id: string };
      await rpc("note.journal", { text: `Analiza zaznaczenia: ${tool} ${Object.values(input).join(" ")} (zadanie ${job.id}, strona ${url})` });
      await browser.notifications.create({ type: "basic", iconUrl: browser.runtime.getURL("icons/akita-128.png"),
        title: `AKITA: uruchomiono ${tool}`, message: `${Object.values(input).join(" ").slice(0, 120)} — wynik w HUB → Narzędzia` });
    } else if (info.menuItemId === "akita-link" && info.linkUrl) {
      const job = (await rpc("tool.start", { tool: "linkscope", input: { url: info.linkUrl } })) as { id: string };
      await rpc("note.journal", { text: `LinkScope: ${info.linkUrl} (zadanie ${job.id}, strona ${url})` });
    } else if (info.menuItemId === "akita-sel") {
      await rpc("note.journal", { text: `> ${String(info.selectionText ?? "").replace(/\n/g, "\n> ")}\n\nŹródło: ${url}` });
    }
    await badge("OK");
  } catch (e) {
    console.error("AKITA:", e);
    await badge("ERR");
  }
});

// ------------------------------------------------------------ obserwacje (ponowne uruchamianie narzędzi i nowe wiersze)

const WKEY = "watches";
const LIVE = ["queued", "running", "cancelling", "prepared"];
const sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));

async function loadWatches(): Promise<Watch[]> {
  const s = await browser.storage.local.get(WKEY);
  return (s[WKEY] as Watch[] | undefined) ?? [];
}
async function saveWatches(w: Watch[]): Promise<void> { await browser.storage.local.set({ [WKEY]: w }); }

async function runWatch(id: string): Promise<Watch | undefined> {
  const all = await loadWatches();
  const w = all.find((x) => x.id === id);
  if (!w || w.running) return w;
  w.running = true; await saveWatches(all);
  try {
    let job = (await rpc("tool.start", { tool: w.tool, input: w.input, route: w.route, case: w.case })) as { id: string; status: string };
    const t0 = Date.now();
    while (LIVE.includes(job.status) && Date.now() - t0 < 30 * 60000) {
      await sleep(4000);
      job = (await rpc("tool.status", { job: job.id, tail: 0 })) as { id: string; status: string };
    }
    if (job.status !== "done") throw new Error(`zadanie ${job.id}: ${job.status}`);
    const r = (await rpc("tool.result", { job: job.id }, 120000)) as { table: ResultTable | null };
    const rows = r.table?.rows ?? [];
    const keys = rows.map((row) => row.join("\u241f"));
    const seen = new Set(w.seen);
    const fresh = rows.filter((_row, i) => !seen.has(keys[i]!));
    const first = w.seen.length === 0;
    w.seen = [...new Set([...w.seen, ...keys])].slice(-5000);
    w.lastRun = new Date().toISOString(); w.lastJob = job.id; w.lastError = ""; w.lastNew = first ? 0 : fresh.length;
    if (!first && fresh.length) {
      w.totalNew = (w.totalNew ?? 0) + fresh.length;
      const cols = r.table?.columns ?? [];
      const md = `**Obserwacja: ${w.title}** — ${fresh.length} nowych wierszy (zadanie ${job.id})\n\n| ${cols.join(" | ")} |\n|${cols.map(() => "---").join("|")}|\n` +
        fresh.slice(0, 25).map((row) => `| ${row.map((c) => c.replace(/\|/g, "/").slice(0, 120)).join(" | ")} |`).join("\n");
      await rpc("note.journal", { text: md, case: w.case });
      await browser.notifications.create(`akita-${w.id}-${Date.now()}`, {
        type: "basic", iconUrl: browser.runtime.getURL("icons/akita-128.png"),
        title: `AKITA: ${fresh.length} nowych — ${w.title}`, message: fresh.slice(0, 3).map((row) => row.slice(0, 3).join(" · ")).join("\n").slice(0, 250),
      });
    }
  } catch (e) {
    w.lastRun = new Date().toISOString(); w.lastError = e instanceof Error ? e.message : String(e);
  } finally {
    const cur = await loadWatches();
    const i = cur.findIndex((x) => x.id === id);
    if (i >= 0) { cur[i] = { ...w, running: false }; await saveWatches(cur); }
  }
  return w;
}

browser.alarms.onAlarm.addListener((a) => { if (a.name.startsWith("watch:")) void runWatch(a.name.slice(6)); });
browser.notifications.onClicked.addListener(() => { void openHub(); });

browser.runtime.onMessage.addListener((msg: unknown, sender: browser.runtime.MessageSender): Promise<unknown> | undefined => {
  const own = sender.id === browser.runtime.id && typeof sender.url === "string" && sender.url.startsWith(browser.runtime.getURL(""));
  const m = msg as WatchMsg;
  if (!own || typeof m !== "object" || m === null || m.type !== "watch") return undefined;
  return (async () => {
    const all = await loadWatches();
    if (m.op === "add" && m.watch) {
      const w: Watch = { ...m.watch, id: crypto.randomUUID().slice(0, 8), seen: [], created: new Date().toISOString(), lastRun: "", lastError: "", lastNew: 0, totalNew: 0, running: false };
      all.push(w); await saveWatches(all);
      await browser.alarms.create(`watch:${w.id}`, { periodInMinutes: Math.max(15, w.minutes), delayInMinutes: 0.1 });
      return w;
    }
    if (m.op === "remove" && m.id) {
      await browser.alarms.clear(`watch:${m.id}`);
      await saveWatches(all.filter((x) => x.id !== m.id));
      return true;
    }
    if (m.op === "run" && m.id) { void runWatch(m.id); return true; }
    return all;
  })();
});

// po restarcie przeglądarki alarmy są odtwarzane z magazynu
void loadWatches().then(async (all) => {
  for (const w of all) if (!(await browser.alarms.get(`watch:${w.id}`))) await browser.alarms.create(`watch:${w.id}`, { periodInMinutes: Math.max(15, w.minutes), delayInMinutes: 1 });
});
