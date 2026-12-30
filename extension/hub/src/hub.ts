// AKITA HUB — interfejs. Wszystkie dane pochodzą z silnika przez tło (background.ts).
import { $, area, btn, download, el, errText, fileToB64, fillTable, fmtSize, inp, msg, rpc, sel, tbl } from "./dom";
import { createEditor } from "./editor";
import { pointsFrom, renderMap } from "./map";
import { renderInto } from "./md";
import { renderStageTools, setupProcess } from "./process";
import type { Watch, WatchMsg } from "./types";
import type { PageReport } from "./pagelab";
import type { Catalog, CatalogModule, ExternalGroup, FileB64, Graph, JobStatus, ResultTable, Route, Tool, ToolParam } from "./types";

type Tab = "tablica" | "plan" | "rozpoznanie" | "ocena" | "weryfikacja" | "raport" | "moduly" | "sprawa" | "dowody" | "log" | "notatnik" | "narzedzia" | "konsola" | "strona" | "serwisy" | "repozytoria" | "przegladarka";
const TABS: readonly Tab[] = ["tablica", "plan", "rozpoznanie", "ocena", "weryfikacja", "raport", "moduly", "sprawa", "dowody", "log", "notatnik", "narzedzia", "konsola", "strona", "serwisy", "repozytoria", "przegladarka"];
const isTab = (s: string | undefined): s is Tab => !!s && (TABS as readonly string[]).includes(s);

const loaders: Partial<Record<Tab, () => Promise<void>>> = {};
let current: Tab = "moduly";

function showErr(e: unknown): void {
  console.error(e);
  const box: Partial<Record<Tab, string>> = { dowody: "evMsg", log: "logMsg", narzedzia: "toolMsg" };
  const id = box[current];
  if (id) msg(id, errText(e), "er"); else alert(errText(e));
}
const reload = (t: Tab = current): void => { loaders[t]?.().catch(showErr); };

// ------------------------------------------------------------ zakładki
function switchTab(t: Tab): void {
  document.querySelectorAll<HTMLButtonElement>("nav button").forEach((b) => b.classList.toggle("on", b.dataset.tab === t));
  document.querySelectorAll<HTMLElement>(".tab").forEach((s) => s.classList.toggle("on", s.id === t));
  current = t;
  history.replaceState(null, "", "#" + t);  // bez przewijania do sekcji o tym id
  window.scrollTo(0, 0);
  const stage = document.querySelector<HTMLButtonElement>(`nav.stagenav button[data-tab="${t}"]`)?.dataset.stage;
  if (stage) void renderStageTools(stage, $(t)).catch(() => undefined);
  reload(t);
  if (t === "konsola") inp("termIn").focus();
}
for (const id of ["tabs", "sidenav"]) $(id).addEventListener("click", (e) => {
  const t = (e.target as HTMLElement).closest<HTMLElement>("button")?.dataset.tab;
  if (isTab(t)) switchTab(t);
});

// ------------------------------------------------------------ katalog modułów (ekran startowy)
let catalog: Catalog | null = null;
const STATUS_LABEL: Record<CatalogModule["status"], string> = { gotowe: "gotowe", "częściowo": "częściowo", plan: "w planie", poza: "poza AKITA" };
const statusCls = (s: CatalogModule["status"]): string => "badge b-" + (s === "częściowo" ? "czesciowo" : s);

loaders.moduly = async () => {
  catalog ??= (await (await fetch(browser.runtime.getURL("catalog.json"))).json()) as Catalog;
  renderCatalog();
};
function openModule(m: CatalogModule): void {
  if (!m.open) return;
  if ("tab" in m.open && isTab(m.open.tab)) switchTab(m.open.tab);
  else if ("tool" in m.open) {
    const id = m.open.tool;
    switchTab("narzedzia");
    void loaders.narzedzia?.().then(() => selectTool(id));
  }
}
function renderCatalog(): void {
  const c = catalog;
  if (!c) return;
  const q = inp("modFilter").value.trim().toLowerCase();
  const st = sel("modStatus").value;
  const match = (m: CatalogModule): boolean =>
    (!st || m.status === st) && (!q || `${m.label} ${m.name} ${m.description} ${m.akita}`.toLowerCase().includes(q));
  const box = $("modGroups");
  box.replaceChildren();
  let n = 0;
  for (const g of c.groups) {
    const mods = c.modules.filter((m) => m.group === g.key && match(m));
    if (!mods.length) continue;
    n += mods.length;
    box.append(el("div", { class: "mgroup" }, el("h3", {}, g.label), el("small", {}, g.hint)),
      el("div", { class: "mgrid" }, ...mods.map((m) => el("div", {
        class: "mcard" + (m.open ? " open" : ""), title: m.open ? "Otwórz w AKITA" : `Planowane: ${m.km}`,
        onclick: () => openModule(m),
      },
        el("div", { class: "mt" }, el("b", {}, m.label), el("span", { class: statusCls(m.status) }, STATUS_LABEL[m.status])),
        el("p", {}, m.description),
        el("div", { class: "ak" }, `AKITA: ${m.akita}` + (m.status !== "gotowe" && m.km !== "—" ? ` · ${m.km}` : ""))))));
  }
  const counts = c.modules.reduce<Record<string, number>>((a, m) => ({ ...a, [m.status]: (a[m.status] ?? 0) + 1 }), {});
  $("modInfo").textContent = `${n} z ${c.modules.length} · gotowe ${counts["gotowe"] ?? 0}, częściowo ${counts["częściowo"] ?? 0}, ` +
    `w planie ${counts["plan"] ?? 0}, poza ${counts["poza"] ?? 0}`;
}
inp("modFilter").addEventListener("input", renderCatalog);
sel("modStatus").addEventListener("change", renderCatalog);

// ------------------------------------------------------------ silnik i sprawy
async function refreshCases(): Promise<string | null> {
  const info = await rpc("ping", {});
  const eng = $("engine");
  eng.textContent = `silnik ${info.version}`;
  eng.className = "pill ok";
  eng.title = info.home;
  const cases = await rpc("case.list", {});
  const s = sel("caseSel");
  s.replaceChildren(...cases.map((c) => el("option", { value: c.slug }, `${c.title} (${c.slug})`)));
  if (!cases.length) s.append(el("option", { value: "" }, "— brak spraw —"));
  s.value = info.case ?? "";
  return info.case;
}
sel("caseSel").addEventListener("change", async () => {
  try { await rpc("case.use", { slug: sel("caseSel").value }); reload(); } catch (e) { showErr(e); }
});
btn("caseNewBtn").addEventListener("click", async () => {
  const t = prompt("Tytuł nowej sprawy:");
  if (!t) return;
  try { await rpc("case.new", { title: t }); await refreshCases(); reload(); } catch (e) { showErr(e); }
});

loaders.sprawa = async () => {
  const c = await refreshCases();
  const box = $("caseInfo");
  if (!c) { box.replaceChildren(el("div", { class: "card" }, "Brak aktywnej sprawy — utwórz ją przyciskiem „+ nowa”.")); return; }
  const s = await rpc("case.show", {});
  const card = (label: string, val: string | number): HTMLElement => el("div", { class: "card" }, el("small", {}, label), el("b", {}, val));
  box.replaceChildren(card("Sprawa", s.title), card("Utworzona", (s.created || "").slice(0, 10)), card("Dowody", s.evidence),
    card("Notatki", s.notes), card("Wpisy LogVault", s.log_entries), card("Status", s.status));
};
btn("journalBtn").addEventListener("click", async () => {
  const t = area("journalText").value.trim();
  if (!t) return;
  try { await rpc("note.journal", { text: t }); area("journalText").value = ""; reload("sprawa"); } catch (e) { showErr(e); }
});

// ------------------------------------------------------------ dowody
loaders.dowody = async () => {
  const rows = await rpc("evidence.list", {});
  fillTable(tbl("evTable"), rows.map((r) => ({ ...r, size: fmtSize(r.size) })),
    [["added", "Dodano"], ["original_name", "Plik"], ["size", "Rozmiar"], ["source", "Źródło"], ["sha256", "SHA-256"]], { sha256: "h" });
};
btn("evAddBtn").addEventListener("click", async () => {
  const files = Array.from(inp("evFile").files ?? []);
  if (!files.length) return msg("evMsg", "Wybierz plik(i)", "er");
  try {
    for (const f of files) {
      const b = await fileToB64(f);
      const r = await rpc("evidence.add", { name: b.name, source: inp("evSource").value || "plik lokalny", data_b64: b.data_b64 }, 300000);
      msg("evMsg", `${r.duplicate ? "Już w sprawie" : "Dodano"}: ${f.name} — ${r.sha256}`, "ok");
    }
    inp("evFile").value = "";
    reload("dowody");
  } catch (e) { showErr(e); }
});
btn("evVerifyBtn").addEventListener("click", async () => {
  try {
    const r = await rpc("evidence.verify", {}, 600000);
    msg("evMsg", r.ok ? `Integralność OK — ${r.files ?? 0} plików` : `PROBLEMY: ${JSON.stringify(r.problems)}`, r.ok ? "ok" : "er");
  } catch (e) { showErr(e); }
});

// ------------------------------------------------------------ LogVault
loaders.log = async () => {
  const rows = await rpc("log.list", { all: inp("logAll").checked, limit: 500 });
  fillTable(tbl("logTable"), rows.reverse().map((r) => ({ ...r, ts: r.ts.replace("T", " ").slice(0, 19), hash: r.hash.slice(0, 16) + "…" })),
    [["seq", "#"], ["ts", "Czas (UTC)"], ["case_slug", "Sprawa"], ["action", "Akcja"], ["tool", "Narzędzie"], ["params", "Parametry"], ["hash", "Hash"]],
    { params: "h", hash: "h" });
};
inp("logAll").addEventListener("change", () => reload("log"));
btn("logVerifyBtn").addEventListener("click", async () => {
  try {
    const r = await rpc("log.verify", {});
    msg("logMsg", r.ok ? `Łańcuch OK — ${r.entries ?? 0} wpisów, głowa ${r.head ?? ""}` : `PROBLEMY: ${JSON.stringify(r.problems)}`, r.ok ? "ok" : "er");
  } catch (e) { showErr(e); }
});
btn("logExportBtn").addEventListener("click", async () => {
  try {
    const rows = await rpc("log.list", { all: true, limit: 0 });
    download(`akita-logvault-${Date.now()}.json`, JSON.stringify(rows, null, 2), "application/json");
  } catch (e) { showErr(e); }
});

btn("stampBtn").addEventListener("click", async () => {
  try {
    msg("logMsg", "Wysyłam skrót głowy LogVault do serwera znaczników czasu…");
    const s = await rpc("stamp.log", {}, 60000);
    const cv = s.crypto_verified === true ? "podpis TSA zweryfikowany" : s.crypto_verified === false ? "PODPIS NIEPOPRAWNY" : "bez weryfikacji podpisu";
    msg("logMsg", `Znacznik ${s.tsa}: ${s.gen_time ?? "?"} UTC dla głowy ${s.target_sha.slice(0, 16)}… — ${cv}`, s.crypto_verified === false ? "er" : "ok");
    reload("log");
  } catch (e) { showErr(e); }
});
btn("stampVerifyBtn").addEventListener("click", async () => {
  try {
    const r = await rpc("stamp.verify", {}, 120000);
    const bad = r.filter((x) => !x.ok);
    msg("logMsg", !r.length ? "Brak znaczników w tej sprawie" : bad.length ? `Problemy w ${bad.length} z ${r.length} znaczników` :
      `Wszystkie ${r.length} znaczniki poprawne (ostatni: ${r[r.length - 1]?.gen_time ?? "?"} UTC)`, bad.length ? "er" : "ok");
  } catch (e) { showErr(e); }
});

// ------------------------------------------------------------ notatnik
let noteRel: string | null = null;
let dirty = false;
loaders.notatnik = async () => {
  const notes = await rpc("note.list", {});
  $("noteList").replaceChildren(...notes.map((n) => el("li", { class: n.rel === noteRel ? "on" : "", onclick: () => { void openNote(n.rel); } }, n.rel)));
};
async function openNote(rel: string): Promise<void> {
  if (dirty && !confirm("Niezapisane zmiany zostaną utracone. Kontynuować?")) return;
  try {
    const r = await rpc("note.read", { rel });
    noteRel = rel;
    dirty = false;
    $("noteRel").textContent = rel;
    editor.set(r.text);
    editor.enable(true);
    btn("noteSaveBtn").disabled = true;
    renderInto($("notePreview"), r.text);
    reload("notatnik");
  } catch (e) { showErr(e); }
}
const editor = createEditor($("noteEditor"), {
  onChange: (text) => { dirty = true; btn("noteSaveBtn").disabled = false; renderInto($("notePreview"), text); },
  onSave: () => { void saveNote(); },
  onWikiLink: (name) => { void openWiki(name); },
});
async function saveNote(): Promise<void> {
  if (!noteRel || !dirty) return;
  try {
    await rpc("note.write", { rel: noteRel, text: editor.get() });
    dirty = false;
    btn("noteSaveBtn").disabled = true;
  } catch (e) { showErr(e); }
}
btn("noteSaveBtn").addEventListener("click", () => { void saveNote(); });
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey && e.key === "s" && current === "notatnik") { e.preventDefault(); void saveNote(); }
});
btn("noteNewBtn").addEventListener("click", async () => {
  const t = inp("noteTitle").value.trim();
  if (!t) return;
  try {
    const r = await rpc("note.new", { title: t });
    inp("noteTitle").value = "";
    await loaders.notatnik?.();
    await openNote(r.rel);
  } catch (e) { showErr(e); }
});
$("notePreview").addEventListener("click", (e) => {
  const t = (e.target as HTMLElement).dataset.note;
  if (t) void openWiki(t);
});
async function openWiki(t: string): Promise<void> {
  const notes = await rpc("note.list", {});
  const n = notes.find((x) => (x.rel.replace(/\.md$/, "").split("/").pop() ?? "").toLowerCase() === t.toLowerCase());
  if (n) await openNote(n.rel);
  else if (confirm(`Notatka „${t}” nie istnieje. Utworzyć?`)) { inp("noteTitle").value = t; btn("noteNewBtn").click(); }
}
window.addEventListener("beforeunload", (e) => { if (dirty) e.preventDefault(); });

// ------------------------------------------------------------ narzędzia
let tools: Tool[] = [];
let tool: Tool | null = null;
let jobSel: string | null = null;
let pollTimer: ReturnType<typeof setTimeout> | undefined;
const STATUS: Record<JobStatus, string> = {
  prepared: "przygotowane", queued: "w kolejce", running: "trwa", done: "gotowe", failed: "błąd",
  timeout: "limit czasu", cancelled: "przerwane", cancelling: "przerywanie",
};
const ROUTE_NAME: Record<Route, string> = { direct: "bezpośrednio", proxy: "proxy", tor: "Tor", none: "offline" };
const LIVE: readonly JobStatus[] = ["queued", "running", "cancelling", "prepared"];

loaders.narzedzia = async () => {
  tools = await rpc("tool.list", {});
  void loadWatches().catch(() => undefined);
  const groups = new Map<string, Tool[]>();
  for (const t of tools) groups.set(t.group, [...(groups.get(t.group) ?? []), t]);
  const ul = $("toolList");
  ul.replaceChildren();
  for (const [g, list] of groups) {
    ul.append(el("li", { class: "grp" }, el("b", {}, g)));
    for (const t of list) {
      ul.append(el("li", { class: (t.available ? "" : "na ") + (tool?.id === t.id ? "on" : ""), "data-tool": t.id, onclick: () => { void selectTool(t.id); } },
        t.title, el("small", {}, t.available ? t.id : `${t.id} — niezainstalowane`)));
    }
  }
  if (tool) await selectTool(tool.id, true);
  await loadJobs();
};

function fieldFor(p: ToolParam): HTMLElement[] {
  const id = "tp_" + p.name;
  const kind = p.kind ?? "value";
  let f: HTMLElement;
  if (kind === "flag") {
    f = el("input", { type: "checkbox", id, checked: ["1", "true", "tak"].includes(String(p.default)) });
  } else if (kind === "file") {
    f = el("input", { type: "file", id, accept: p.ext?.join(",") });
  } else if (kind === "lines") {
    f = el("textarea", { id, rows: 4, placeholder: "po jednym w linii" });
  } else if (p.choices) {
    const s = el("select", { id }, ...p.choices.map((c) => el("option", { value: c }, c)));
    if (p.default !== undefined) s.value = String(p.default);
    f = s;
  } else if (kind === "run") {
    f = el("select", { id });
  } else {
    f = el("input", { id, placeholder: p.default !== undefined ? `domyślnie ${p.default}` : kind === "list" ? "wartości po spacji/przecinku" : "" });
  }
  return [el("label", { for: id }, (p.label ?? p.name) + (p.required ? " *" : "")), f];
}

async function selectTool(id: string, keep = false): Promise<void> {
  const t = tools.find((x) => x.id === id);
  if (!t) return;
  tool = t;
  document.querySelectorAll<HTMLLIElement>("#toolList li").forEach((li) => li.classList.toggle("on", li.dataset.tool === t.id));
  $("toolTitle").textContent = t.title;
  $("toolDesc").textContent = (t.description || "") + (t.source ? `  Źródło: ${t.source.repo} @ ${t.source.commit.slice(0, 12)}` : "");
  if (!keep) {
    $("toolForm").replaceChildren(...t.params.flatMap(fieldFor));
    const jobs = await rpc("tool.jobs", {});
    for (const p of t.params.filter((x) => x.kind === "run")) {
      const ok = jobs.filter((j) => (!p.of || p.of.includes(j.tool)) && j.status === "done");
      sel("tp_" + p.name).replaceChildren(...ok.map((j) => el("option", { value: j.id }, j.id)));
    }
    sel("toolRoute").replaceChildren(...t.routes.map((r) => el("option", { value: r }, ROUTE_NAME[r])));
  }
  btn("toolRunBtn").disabled = !t.available;
  btn("watchBtn").disabled = !t.available || t.params.some((p) => p.kind === "file" || p.kind === "run");
  btn("toolInstallBtn").hidden = t.available;
  msg("toolMsg", t.available ? "" : `Wymaga instalacji: ${t.install ?? ""}`);
  await renderSecrets(t);
}

async function renderSecrets(t: Tool): Promise<void> {
  const group = t.secret_group ?? t.id;
  if (!t.secrets.length) { $("secretBox").hidden = true; return; }
  $("secretBox").hidden = false;
  const have = new Set((await rpc("secret.list", {})).filter((s) => s.group === group).map((s) => s.name));
  $("secretRows").replaceChildren(...t.secrets.map((n) => {
    const field = el("input", { type: "password", placeholder: have.has(n) ? "zapisany — wpisz, aby zmienić" : "brak", autocomplete: "off" });
    const save = async (e: Event): Promise<void> => {
      e.preventDefault();
      if (!field.value) return;
      try { await rpc("secret.set", { group, name: n, value: field.value }); field.value = ""; await renderSecrets(t); } catch (err) { showErr(err); }
    };
    return el("div", { class: "row" }, el("code", {}, `${group}/${n}`), field,
      el("button", { onclick: (e) => { void save(e); } }, "Zapisz"), have.has(n) ? el("span", { class: "msg ok" }, "✓") : "");
  }));
}

async function collectInput(t: Tool): Promise<Record<string, string | FileB64>> {
  const input: Record<string, string | FileB64> = {};
  for (const p of t.params) {
    const kind = p.kind ?? "value";
    const f = document.getElementById("tp_" + p.name);
    if (f instanceof HTMLInputElement && kind === "flag") input[p.name] = f.checked ? "true" : "false";
    else if (f instanceof HTMLInputElement && kind === "file") { const file = f.files?.[0]; if (file) input[p.name] = await fileToB64(file); }
    else if (f instanceof HTMLInputElement || f instanceof HTMLTextAreaElement || f instanceof HTMLSelectElement) {
      if (f.value.trim()) input[p.name] = f.value;
    }
  }
  return input;
}

btn("toolRunBtn").addEventListener("click", async (e) => {
  e.preventDefault();
  const t = tool;
  if (!t) return;
  try {
    btn("toolRunBtn").disabled = true;
    const job = await rpc("tool.start", { tool: t.id, input: await collectInput(t), route: sel("toolRoute").value as Route }, 300000);
    msg("toolMsg", `Uruchomiono: ${job.id}`, "ok");
    jobSel = job.id;
    resJob = null;
    await loadJobs();
    void poll();
  } catch (err) { msg("toolMsg", errText(err), "er"); } finally { btn("toolRunBtn").disabled = !t.available; }
});

btn("toolInstallBtn").addEventListener("click", async (e) => {
  e.preventDefault();
  const t = tool;
  if (!t) return;
  try {
    const r = await rpc("tool.install", { tool: t.id });
    msg("toolMsg", `Instaluję (klon repozytorium + venv, może potrwać kilka minut)… log: ${r.log}`);
    const iv = setInterval(async () => {
      const x = (await rpc("tool.list", {})).find((y) => y.id === t.id);
      if (x?.available) { clearInterval(iv); msg("toolMsg", "Zainstalowano.", "ok"); reload("narzedzia"); }
    }, 5000);
  } catch (err) { showErr(err); }
});

async function loadJobs(): Promise<void> {
  const jobs = await rpc("tool.jobs", {});
  const t = tbl("jobTable");
  t.replaceChildren(el("tr", {}, ...["Zadanie", "Narzędzie", "Status", "Exit", "Pliki", "Czas [s]"].map((h) => el("th", {}, h))));
  for (const j of jobs) {
    t.append(el("tr", { class: "job" + (j.id === jobSel ? " sel" : ""), onclick: () => { jobSel = j.id; resJob = null; void loadJobs(); void poll(); } },
      el("td", { class: "h" }, j.id), el("td", {}, j.tool), el("td", { class: "st-" + j.status }, STATUS[j.status] ?? j.status),
      el("td", {}, j.exit ?? ""), el("td", {}, j.files ?? ""), el("td", {}, j.seconds ?? "")));
  }
  if (!jobs.length) t.append(el("tr", {}, el("td", { colspan: 6 }, "brak zadań")));
}

async function poll(): Promise<void> {
  clearTimeout(pollTimer);
  if (!jobSel || current !== "narzedzia") return;
  try {
    const j = await rpc("tool.status", { job: jobSel });
    $("jobId").textContent = `${j.id} — ${STATUS[j.status] ?? j.status}` +
      (j.manifest_sha ? ` · manifest ${j.manifest_sha.slice(0, 16)}… · LogVault #${j.log_seq ?? "?"}` : "");
    const out = $("toolOut");
    out.textContent = (j.stdout ?? "") + (j.stderr ? "\n--- stderr ---\n" + j.stderr : "") + (j.error ? "\n" + j.error : "");
    out.scrollTop = out.scrollHeight;
    const live = LIVE.includes(j.status);
    btn("jobCancelBtn").hidden = !live;
    if (live) { showRaw(true); pollTimer = setTimeout(() => { void poll(); }, 2000); }
    else { await loadJobs(); if (resJob !== j.id) await loadResult(j.id); }
  } catch (e) { msg("toolMsg", errText(e), "er"); }
}
btn("jobCancelBtn").addEventListener("click", async () => {
  if (jobSel && confirm("Przerwać zadanie?")) {
    try { await rpc("tool.cancel", { job: jobSel }); void poll(); } catch (e) { showErr(e); }
  }
});

// ------------------------------------------------------------ wyniki jako tabela
let resJob: string | null = null;
let res: ResultTable | null = null;
let sortCol = -1;
let sortDir = 1;

function showRaw(raw: boolean): void {
  $("toolOut").hidden = !raw;
  $("resWrap").hidden = raw;
  $("resSummary").hidden = raw;
  if (raw) $("resMap").hidden = true;
  btn("resRawBtn").textContent = raw ? "Tabela" : "Surowy log";
}
async function loadResult(jobId: string, file?: string): Promise<void> {
  resJob = jobId;
  const r = await rpc("tool.result", file ? { job: jobId, file } : { job: jobId }, 120000);
  $("resBar").hidden = !r.files.length;
  if (!r.table) { res = null; tbl("resTable").replaceChildren(); $("resSummary").replaceChildren(); showRaw(true); return; }
  sel("resFile").replaceChildren(...r.files.map((f) => el("option", { value: f.rel }, `${f.rel} (${fmtSize(f.size)})`)));
  sel("resFile").value = r.file ?? "";
  res = r.table;
  sortCol = -1;
  sortDir = 1;
  inp("resFilter").value = "";
  $("resSummary").replaceChildren(...Object.entries(res.summary).map(([k, v]) => el("div", { class: "card" }, el("small", {}, k), el("b", {}, v))));
  showRaw(false);
  $("resMap").hidden = true;
  const n = pointsFrom(res).length;
  btn("resMapBtn").hidden = n === 0;
  btn("resMapBtn").textContent = `Mapa (${n})`;
  renderResult();
}
const toNum = (s: string): number => Number(s.replace(",", "."));
const isNum = (s: string): boolean => s !== "" && !Number.isNaN(toNum(s));

function viewRows(t: ResultTable): string[][] {
  const q = inp("resFilter").value.trim().toLowerCase();
  const rows = q ? t.rows.filter((r) => r.some((c) => c.toLowerCase().includes(q))) : t.rows.slice();
  if (sortCol >= 0) {
    const c = sortCol;
    const num = rows.every((r) => (r[c] ?? "") === "" || isNum(r[c] ?? ""));
    rows.sort((a, b) => {
      const x = a[c] ?? "", y = b[c] ?? "";
      return sortDir * (num ? (toNum(x) || 0) - (toNum(y) || 0) : x.localeCompare(y, "pl"));
    });
  }
  return rows;
}
function renderResult(): void {
  const t = res;
  if (!t) return;
  const rows = viewRows(t);
  const head = el("tr", {}, ...t.columns.map((c, i) => el("th", {
    class: i === sortCol ? (sortDir > 0 ? "asc" : "desc") : "", title: "sortuj",
    onclick: () => { sortDir = sortCol === i ? -sortDir : 1; sortCol = i; renderResult(); },
  }, c)));
  const body = rows.slice(0, 1000).map((r) => el("tr", {}, ...t.columns.map((_c, i) => {
    const v = r[i] ?? "";
    return el("td", { class: isNum(v) ? "num" : "", title: v.length > 60 ? v : "", ondblclick: (e) => (e.currentTarget as HTMLElement).classList.toggle("open") },
      /^https?:\/\/\S+$/.test(v) ? el("a", { href: v, target: "_blank", rel: "noopener noreferrer" }, v) : v);
  })));
  tbl("resTable").replaceChildren(head, ...body);
  const shown = t.rows.length < t.total ? ` (podgląd ${t.rows.length} z ${t.total}; pełne dane w pliku-dowodzie)` : "";
  $("resInfo").textContent = `${rows.length} wierszy${shown} · ${t.columns.length} kolumn · dwuklik rozwija komórkę`;
}
inp("resFilter").addEventListener("input", () => { renderResult(); if (res && !$("resMap").hidden) renderMap($("resMap"), res, viewRows(res)); });
btn("resMapBtn").addEventListener("click", () => {
  if (!res) return;
  const box = $("resMap");
  box.hidden = !box.hidden;
  if (!box.hidden) { showRaw(false); box.hidden = false; renderMap(box, res, viewRows(res)); }
});
sel("resFile").addEventListener("change", () => {
  if (resJob) loadResult(resJob, sel("resFile").value).catch((err: unknown) => msg("toolMsg", errText(err), "er"));
});
btn("resRawBtn").addEventListener("click", () => showRaw($("toolOut").hidden));
btn("resCsvBtn").addEventListener("click", () => {
  const t = res;
  if (!t) return;
  const q = (s: string): string => (/[",;\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s);
  const csv = [t.columns, ...viewRows(t)].map((r) => r.map(q).join(",")).join("\n");
  download(`${resJob ?? "wynik"}_${(sel("resFile").value || "wynik").replace(/[/\\]/g, "_")}.csv`, "\ufeff" + csv, "text/csv");
});

// ------------------------------------------------------------ konsola
const hist: string[] = [];
let hi = 0;
function term(text: string, cls = ""): void {
  const t = $("term");
  t.append(el("span", { class: cls }, text));
  t.scrollTop = t.scrollHeight;
}
term("AKITA — konsola silnika. Polecenia jak w CLI (bez 'akita'). 'help' — pomoc, 'clear' — czyść.\n");
const HELP = [
  'case new "tytuł" | case use <slug> | case list | case show',
  "evidence list | evidence verify",
  "log list [-n N] [--all] | log verify | log export",
  'note add "tekst" | note new "tytuł" | note list',
  "tool list | info <id> | run <id> [wartość] [-p k=v] [--route tor] | start | jobs | status <id> | result <id>",
  "--json <polecenie>",
].join("\n") + "\n";
inp("termIn").addEventListener("keydown", async (e) => {
  const box = inp("termIn");
  if (e.key === "ArrowUp") { if (hi > 0) box.value = hist[--hi] ?? ""; e.preventDefault(); return; }
  if (e.key === "ArrowDown") {
    if (hi < hist.length - 1) box.value = hist[++hi] ?? ""; else { hi = hist.length; box.value = ""; }
    e.preventDefault();
    return;
  }
  if (e.key !== "Enter") return;
  const line = box.value.trim();
  box.value = "";
  if (!line) return;
  hist.push(line);
  hi = hist.length;
  term(`akita> ${line}\n`, "t-cmd");
  if (line === "clear") { $("term").replaceChildren(); return; }
  if (line === "help") { term(HELP); return; }
  try {
    const r = await rpc("cli.exec", { line }, 1000000);
    if (r.stdout) term(r.stdout.endsWith("\n") ? r.stdout : r.stdout + "\n");
    if (r.stderr) term(r.stderr.endsWith("\n") ? r.stderr : r.stderr + "\n", "t-err");
    refreshCases().catch(() => undefined);
  } catch (err) { term(errText(err) + "\n", "t-err"); }
});

// ------------------------------------------------------------ graf powiązań sprawy
const NS = "http://www.w3.org/2000/svg";
function svg<K extends keyof SVGElementTagNameMap>(tag: K, a: Record<string, string | number> = {}): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(a)) e.setAttribute(k, String(v));
  return e;
}
function drawGraph(g: Graph): void {
  const box = $("graphBox");
  box.replaceChildren();
  if (!g.edges.length) { box.append(el("p", { class: "msg" }, "Brak powiązań. Uruchom narzędzia zwracające relacje (IPScope, RegistryPL, CorpScope, ChainLab, SafeCheck, LinkScope).")); return; }
  const W = Math.max(box.clientWidth || 900, 600), H = 560;
  const N = g.nodes.map((n, i) => ({ ...n, x: W / 2 + Math.cos(i) * (80 + i * 3), y: H / 2 + Math.sin(i) * (80 + i * 3), vx: 0, vy: 0 }));
  const idx = new Map(N.map((n, i) => [n.id, i]));
  const E = g.edges.map((e) => ({ ...e, a: idx.get(e.od), b: idx.get(e.do) })).filter((e): e is typeof e & { a: number; b: number } => e.a !== undefined && e.b !== undefined);
  for (let it = 0; it < 300; it++) {           // prosty układ siłowy (Fruchterman-Reingold)
    const k = Math.sqrt((W * H) / N.length) * 0.6, t = 10 * (1 - it / 300) + 0.5;
    for (const a of N) { a.vx = 0; a.vy = 0; }
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const a = N[i]!, b = N[j]!; let dx = a.x - b.x, dy = a.y - b.y; const d = Math.hypot(dx, dy) || 0.01;
      const f = (k * k) / d / d; dx *= f; dy *= f; a.vx += dx; a.vy += dy; b.vx -= dx; b.vy -= dy;
    }
    for (const e of E) {
      const a = N[e.a]!, b = N[e.b]!; const dx = a.x - b.x, dy = a.y - b.y, d = Math.hypot(dx, dy) || 0.01, f = d / k;
      a.vx -= dx * f; a.vy -= dy * f; b.vx += dx * f; b.vy += dy * f;
    }
    for (const a of N) {
      const v = Math.hypot(a.vx, a.vy) || 1; a.x += (a.vx / v) * Math.min(v, t); a.y += (a.vy / v) * Math.min(v, t);
      a.x = Math.min(W - 20, Math.max(20, a.x)); a.y = Math.min(H - 20, Math.max(20, a.y));
    }
  }
  const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: H, class: "graph" });
  for (const e of E) {
    const a = N[e.a]!, b = N[e.b]!;
    const l = svg("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "g-edge" });
    const tt = svg("title"); tt.textContent = `${e.od} — ${e.relacja} → ${e.do} (${e.źródło})`; l.append(tt); s.append(l);
  }
  for (const n of N) {
    const gr = svg("g", { class: "g-node" });
    gr.append(svg("circle", { cx: n.x, cy: n.y, r: 4 + Math.min(10, n.stopień * 1.5) }));
    const tx = svg("text", { x: n.x + 8, y: n.y + 4 }); tx.textContent = n.id.length > 34 ? n.id.slice(0, 32) + "…" : n.id;
    const tt = svg("title"); tt.textContent = `${n.id} (powiązań: ${n.stopień})`;
    gr.append(tx, tt); s.append(gr);
  }
  box.append(s, el("p", { class: "msg" }, `${N.length} węzłów, ${E.length} krawędzi. Najedź na element, aby zobaczyć szczegóły.`));
}
btn("graphBtn").addEventListener("click", async () => {
  try { drawGraph(await rpc("case.graph", {})); } catch (e) { showErr(e); }
});
btn("reportBtn").addEventListener("click", () => {
  switchTab("narzedzia");
  void loaders.narzedzia?.().then(() => selectTool("report"));
});

// ------------------------------------------------------------ serwisy zewnętrzne (katalog z C.A.T. 15_CAT_EXTERNAL)
let external: ExternalGroup[] | null = null;
function renderExternal(): void {
  if (!external) return;
  const q = inp("extFilter").value.trim().toLowerCase();
  const box = $("extGroups"); box.replaceChildren();
  let n = 0;
  for (const g of external) {
    const items = g.items.filter(([name, url, d]) => !q || `${name} ${url} ${d} ${g.t}`.toLowerCase().includes(q));
    if (!items.length) continue;
    n += items.length;
    box.append(el("div", { class: "mgroup" }, el("h3", {}, g.t), el("small", {}, g.d)),
      el("div", { class: "mgrid" }, ...items.map(([name, url, d]) => el("a", { class: "mcard open", href: url, target: "_blank", rel: "noopener noreferrer" },
        el("div", { class: "mt" }, el("b", {}, name)), el("p", {}, d), el("div", { class: "ak" }, new URL(url).hostname)))));
  }
  $("extInfo").textContent = `${n} serwisów w ${external.length} grupach`;
}
loaders.serwisy = async () => {
  external ??= (await (await fetch(browser.runtime.getURL("external.json"))).json()) as ExternalGroup[];
  renderExternal();
};
inp("extFilter").addEventListener("input", renderExternal);

// ------------------------------------------------------------ repozytoria open source (awesome-osint-repos, MIT)
type RepoItem = [string, string, string, string, number, string, string];
let repos: { t: string; items: RepoItem[] }[] | null = null;
function renderRepos(): void {
  if (!repos) return;
  const q = inp("repoFilter").value.trim().toLowerCase();
  const only = (document.getElementById("repoInteg") as HTMLInputElement).checked;
  const box = $("repoGroups"); box.replaceChildren();
  let n = 0;
  for (const g of repos) {
    const items = g.items.filter(([name, url, d, lic, , input, id]) => (!only || id) && (!q || `${name} ${url} ${d} ${lic} ${input} ${g.t}`.toLowerCase().includes(q)));
    if (!items.length) continue;
    n += items.length;
    box.append(el("div", { class: "mgroup" }, el("h3", {}, `${g.t} (${items.length})`)),
      el("div", { class: "mgrid" }, ...items.map(([name, url, d, lic, stars, input, id]) => el("a", { class: "mcard open", href: url, target: "_blank", rel: "noopener noreferrer" },
        el("div", { class: "mt" }, el("b", {}, name), id ? el("span", { class: "badge" }, `w AKITA: ${id}`) : el("span", {})),
        el("p", {}, d), el("div", { class: "ak" }, `${lic} · ★ ${stars} · wejście: ${input || "—"}`)))));
  }
  $("repoInfo").textContent = `${n} repozytoriów open source (źródło: awesome-osint-repos, MIT)`;
}
loaders.repozytoria = async () => {
  repos ??= (await (await fetch(browser.runtime.getURL("repos.json"))).json()) as { t: string; items: RepoItem[] }[];
  renderRepos();
};
inp("repoFilter").addEventListener("input", renderRepos);
document.getElementById("repoInteg")!.addEventListener("change", renderRepos);

// ------------------------------------------------------------ przeglądarka: karty, ciasteczka, kontenery
type TabRow = { okno: number; tytuł: string; adres: string; kontener: string };
let tabRows: TabRow[] = [];
loaders.przegladarka = async () => {
  const tabs = await browser.tabs.query({});
  const names = new Map<string, string>();
  try { for (const c of await browser.contextualIdentities.query({})) names.set(c.cookieStoreId, c.name); } catch { /* kontenery wyłączone */ }
  tabRows = tabs.filter((t) => t.url && !t.url.startsWith("moz-extension:")).map((t) => ({
    okno: t.windowId ?? 0, tytuł: t.title ?? "", adres: t.url ?? "", kontener: names.get(t.cookieStoreId ?? "") ?? "domyślny" }));
  fillTable(tbl("tabsTable"), tabRows, [["okno", "okno"], ["kontener", "kontener"], ["tytuł", "tytuł"], ["adres", "adres"]]);
  msg("browserMsg", `${tabRows.length} otwartych kart`);
};
function tabsMarkdown(): string {
  const now = new Date().toISOString();
  return `# Otwarte karty (${now})\n\n| okno | kontener | tytuł | adres |\n|---|---|---|---|\n` +
    tabRows.map((r) => `| ${r.okno} | ${r.kontener} | ${r.tytuł.replace(/\|/g, "/")} | ${r.adres} |`).join("\n") + "\n";
}
btn("tabsNoteBtn").addEventListener("click", async () => {
  try { const n = await rpc("note.new", { title: "Otwarte karty", body: tabsMarkdown() }); msg("browserMsg", `Zapisano notatkę ${n.rel} (SHA-256 ${n.sha256.slice(0, 12)}…)`); } catch (e) { showErr(e); }
});
btn("tabsEvBtn").addEventListener("click", async () => {
  try {
    const data = btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(tabRows, null, 2))));
    const r = await rpc("evidence.add", { name: `karty-${Date.now()}.json`, source: "HUB: lista kart", data_b64: data });
    msg("browserMsg", `Dowód zapisany: ${r.sha256.slice(0, 16)}…`);
  } catch (e) { showErr(e); }
});
btn("cookiesBtn").addEventListener("click", async () => {
  try {
    const ok = await browser.permissions.request({ origins: ["<all_urls>"] });
    if (!ok) { msg("browserMsg", "Brak zgody na dostęp do ciasteczek."); return; }
    const [t] = await browser.tabs.query({ active: true, lastFocusedWindow: true });
    const url = inp("cookieUrl").value.trim() || t?.url || "";
    if (!/^https?:/.test(url)) { msg("browserMsg", "Podaj adres http(s)."); return; }
    const list = await browser.cookies.getAll({ url });
    const rows = list.map((c) => ({ nazwa: c.name, domena: c.domain, ścieżka: c.path, wygasa: c.expirationDate ? new Date(c.expirationDate * 1000).toISOString() : "sesja",
      flagi: [c.secure && "Secure", c.httpOnly && "HttpOnly", c.sameSite].filter(Boolean).join(" "), wartość: c.value.slice(0, 80) }));
    fillTable(tbl("cookieTable"), rows, [["nazwa", "nazwa"], ["domena", "domena"], ["ścieżka", "ścieżka"], ["wygasa", "wygasa"], ["flagi", "flagi"], ["wartość", "wartość (80 zn.)"]]);
    msg("browserMsg", `${rows.length} ciasteczek dla ${url}`);
  } catch (e) { showErr(e); }
});
btn("containerBtn").addEventListener("click", async () => {
  try {
    const name = `AKITA ${sel("caseSel").value || "sprawa"}`;
    const c = await browser.contextualIdentities.create({ name, color: "toolbar", icon: "fingerprint" });
    await browser.tabs.create({ cookieStoreId: c.cookieStoreId, url: "about:blank" });
    msg("browserMsg", `Utworzono kontener „${name}” — izolowane ciasteczka i sesje dla tej sprawy.`);
  } catch (e) { showErr(new Error("Kontenery są wyłączone: about:config → privacy.userContext.enabled = true. " + errText(e))); }
});

// ------------------------------------------------------------ PageLab (wynik analizy strony)
function section(title: string, cols: string[], rows: (string | number)[][], action?: (r: (string | number)[]) => HTMLElement | null): HTMLElement {
  const t = el("table", { class: "grid" }, el("tr", {}, ...cols.map((c) => el("th", {}, c)), action ? el("th", {}, "") : null));
  for (const r of rows.slice(0, 500)) t.append(el("tr", {}, ...r.map((v) => {
    const s = String(v);
    return el("td", { class: typeof v === "number" ? "num" : "" }, /^https?:\/\/\S+$/.test(s) ? el("a", { href: s, target: "_blank", rel: "noopener noreferrer" }, s) : s);
  }), action ? el("td", {}, action(r)) : null));
  return el("details", { open: rows.length > 0 && rows.length <= 40 }, el("summary", {}, `${title} (${rows.length})`), rows.length ? t : el("p", { class: "msg" }, "brak"));
}
const runTool = (tool: string, input: Record<string, string>): HTMLElement => el("button", { onclick: async () => {
  try { const j = await rpc("tool.start", { tool, input }); msg("toolMsg", `Uruchomiono ${tool}: ${j.id}`, "ok"); switchTab("narzedzia"); void loaders.narzedzia?.(); }
  catch (e) { showErr(e); } } }, tool);
loaders.strona = async () => {
  const s = await browser.storage.local.get("pagelab:last");
  const r = s["pagelab:last"] as PageReport | undefined;
  if (!r) return;
  const host = new URL(r.url).hostname;
  $("pageInfo").replaceChildren("Analiza: ", el("a", { href: r.url, target: "_blank", rel: "noopener noreferrer" }, r.title || r.url), ` · ${r.when.slice(0, 19).replace("T", " ")} UTC · `,
    runTool("ipscope", { trop: host }), " ", runTool("timelab", { url: host }), " ", runTool("safecheck", { domena: host }), " ", runTool("linkscope", { url: r.url }));
  $("pageCards").replaceChildren(...Object.entries({ ...r.counts, "identyfikatory śledzące": r.ids.length, "profile społecznościowe": r.social.length, kontakty: r.contacts.length, język: r.lang || "—" })
    .map(([k, v]) => el("div", { class: "card" }, el("small", {}, k), el("b", {}, v))));
  $("pageSections").replaceChildren(
    section("Identyfikatory śledzące i weryfikacyjne (pivot: inne strony z tym samym ID)", ["rodzaj", "identyfikator", "szukaj powiązań"], r.ids),
    section("Kontakty i identyfikatory", ["rodzaj", "wartość"], r.contacts, (row) => {
      const v = String(row[1]);
      if (String(row[0]).startsWith("e-mail")) return runTool("mailscope", { email: v });
      if (String(row[0]).startsWith("telefon")) return runTool("phonescope", { numer: v });
      const nip = /NIP[:\s]*([\d-]+)/i.exec(v); if (nip) return runTool("registrypl", { nip: nip[1]!.replace(/-/g, "") });
      const krs = /KRS[:\s]*(\d{10})/i.exec(v); return krs ? runTool("registrypl", { krs: krs[1]! }) : null;
    }),
    section("Profile społecznościowe", ["serwis", "adres"], r.social),
    section("Skrypty śledzące", ["usługa", "skrypt"], r.trackers),
    section("Domeny zewnętrzne", ["domena", "linków"], r.external, (row) => runTool("ipscope", { trop: String(row[0]) })),
    section("Metadane", ["pole", "wartość"], r.meta),
    section("Formularze", ["akcja", "metoda", "pola"], r.forms),
    section("Ramki (iframe)", ["adres"], r.iframes.map((x) => [x])),
    section("Skrypty zewnętrzne", ["adres"], r.scripts.map((x) => [x])),
    section("Dane strukturalne JSON-LD", ["treść"], r.jsonld.map((x) => [x])),
    section("Wszystkie linki", ["adres", "tekst", "rodzaj"], r.links),
  );
};

// ------------------------------------------------------------ obserwacje
const watchMsg = async (m: Omit<WatchMsg, "type">): Promise<unknown> => browser.runtime.sendMessage({ type: "watch", ...m });
async function loadWatches(): Promise<void> {
  const all = (await watchMsg({ op: "list" })) as Watch[];
  const t = tbl("watchTable");
  t.replaceChildren(el("tr", {}, ...["narzędzie / parametry", "sprawa", "co", "ostatnio", "nowe (ostatnio / łącznie)", ""].map((h) => el("th", {}, h))));
  for (const w of all) {
    t.append(el("tr", {},
      el("td", {}, el("b", {}, w.title), " ", Object.entries(w.input).map(([k, v]) => `${k}=${v}`).join(", ")),
      el("td", {}, w.case), el("td", {}, w.minutes >= 60 ? `${w.minutes / 60} h` : `${w.minutes} min`),
      el("td", { title: w.lastError }, w.running ? "trwa…" : (w.lastRun ? w.lastRun.slice(0, 16).replace("T", " ") + (w.lastError ? " (błąd)" : "") : "—")),
      el("td", { class: "num" }, `${w.lastNew} / ${w.totalNew}`),
      el("td", {}, el("button", { onclick: () => { void watchMsg({ op: "run", id: w.id }).then(() => setTimeout(() => void loadWatches(), 800)); } }, "Teraz"),
        el("button", { onclick: () => { if (confirm(`Usunąć obserwację „${w.title}”?`)) void watchMsg({ op: "remove", id: w.id }).then(loadWatches); } }, "Usuń"))));
  }
  if (!all.length) t.append(el("tr", {}, el("td", { colspan: 6, class: "msg" }, "Brak obserwacji. Wybierz narzędzie, wypełnij parametry i kliknij „Obserwuj”.")));
}
btn("watchBtn").addEventListener("click", async () => {
  const t = tool;
  if (!t) return;
  try {
    const input = await collectInput(t);
    const plain: Record<string, string> = {};
    for (const [k, v] of Object.entries(input)) if (typeof v === "string") plain[k] = v;
    const c = sel("caseSel").value;
    if (!c) throw new Error("Najpierw wybierz sprawę");
    const minutes = Number(sel("watchEvery").value);
    const first = Object.values(plain).find((v) => v) ?? "";
    await watchMsg({ op: "add", watch: { title: `${t.title.split(" — ")[0]}: ${first.slice(0, 40)}`, tool: t.id, input: plain, route: sel("toolRoute").value as Route, case: c, minutes } });
    msg("toolMsg", "Obserwacja dodana — pierwsze uruchomienie tworzy punkt odniesienia.", "ok");
    setTimeout(() => void loadWatches(), 800);
  } catch (e) { msg("toolMsg", errText(e), "er"); }
});
setInterval(() => { if (current === "narzedzia") void loadWatches().catch(() => undefined); }, 15000);

// ------------------------------------------------------------ proces dochodzenia (Tablica, etapy, Ctrl+K)
setupProcess({
  register: (tab, f) => { if (isTab(tab)) loaders[tab] = f; },
  isCurrent: (tab) => current === tab,
  go: (tab) => { if (isTab(tab)) switchTab(tab); },
  openTool: (id) => { switchTab("narzedzia"); void loaders.narzedzia?.().then(() => selectTool(id)); },
});
$("homeBtn").addEventListener("click", () => switchTab("moduly"));

window.addEventListener("hashchange", () => {
  const t = location.hash.slice(1);
  if (isTab(t) && t !== current) switchTab(t);
});

// ------------------------------------------------------------ start
void (async () => {
  const t = location.hash.slice(1);
  try { await refreshCases(); } catch (e) {
    switchTab("moduly");
    const eng = $("engine");
    eng.textContent = "silnik niedostępny";
    eng.className = "pill er";
    eng.title = errText(e);
    $("caseInfo").replaceChildren(el("div", { class: "card" },
      `Brak połączenia z silnikiem: ${errText(e)}. W PowerShell uruchom: akita host install, a potem przeładuj rozszerzenie.`));
    return;
  }
  switchTab(isTab(t) ? t : "moduly");
})();
