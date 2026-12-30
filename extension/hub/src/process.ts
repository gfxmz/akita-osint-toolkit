// Proces dochodzenia w HUB: Tablica, etapy Protokołu z Berkeley i paleta Ctrl+K.
// Dane i logika w silniku (akita.board) – te same co w CLI: akita status / board / task / plan / triage / verify / suggest.
import { $, btn, el, errText, inp, msg, rpc, sel } from "./dom";
import type { Board, BoardStatus, Column, Evidence, PinKind, StageId, Suggest, Task, Verdict } from "./types";

export interface ProcessHost {
  register(tab: string, loader: () => Promise<void>): void;
  isCurrent(tab: string): boolean;
  go(tab: string): void;
  openTool(id: string): void;
}

// Narzędzia przypisane do etapów (górny pasek). Kolejność = sugerowana kolejność użycia.
const STAGE_TOOLS: Record<string, { hint: string; tools: string[] }> = {
  plan: { hint: "Przegląd literatury i wcześniejszych ustaleń przed sformułowaniem pytań.", tools: ["slr-oa", "slr-metadata", "slr-snowball", "multisearch"] },
  rozpoznanie: { hint: "Wyszukiwanie i monitorowanie: osoby, konta, domeny, infrastruktura, miejsca.",
    tools: ["multisearch", "maigret", "sherlock", "user-scanner", "linkook", "holehe", "socialscan", "ignorant", "phonescope", "mailscope", "permutator",
      "translit", "dns", "rdap", "crtsh", "puncia", "dnstwist", "ipscope", "registrypl", "corpscope", "geoquery", "eter", "radar", "ais", "spectrum",
      "onionsearch", "nitter", "telegram-crawl", "tg-phone", "bazar"] },
  ocena: { hint: "Szybki podgląd przed decyzją o zebraniu: czy strona jest bezpieczna i istotna.", tools: ["safecheck", "headers", "linkscope", "trafilatura"] },
  zbieranie: { hint: "Pobieranie i utrwalanie materiału. Zrzuty i PageLab: menu kontekstowe na stronie.",
    tools: ["linkscope", "trafilatura", "waymore", "gallery-dl", "videolab", "telegram-fetch", "nitter", "markitdown", "headers", "socid"] },
  zabezpieczenie: { hint: "Sumy SHA-256 i LogVault działają automatycznie. Znacznik czasu RFC 3161: LogVault → Znacznik czasu.", tools: ["filelab"] },
  weryfikacja: { hint: "Źródło, plik, treść: metadane, czas, miejsce, spójność.",
    tools: ["filelab", "lenslab", "factlab", "timelab", "gnomon", "shadowfinder", "raylab", "geoconvert", "stamp", "safecheck", "traceroute"] },
  analiza: { hint: "Powiązania, wzorce, przepływy, sieci.", tools: ["chainlab", "patternlab", "telegram-network", "corpscope", "guardian", "linkook", "geoquery"] },
  raport: { hint: "Raport sprawy z przebiegiem dochodzenia.", tools: ["report"] },
};
let toolCache: { id: string; title: string; available: boolean; description?: string }[] | null = null;

export async function renderStageTools(stage: string, section: HTMLElement): Promise<void> {
  const cfg = STAGE_TOOLS[stage];
  if (!cfg) return;
  toolCache ??= await rpc("tool.list", {});
  const byId = new Map(toolCache.map((t) => [t.id, t]));
  section.querySelector(":scope > .stagetools")?.remove();
  const list = cfg.tools.map((id) => byId.get(id)).filter((t): t is NonNullable<typeof t> => !!t);
  const box = el("details", { class: "stagetools", open: true },
    el("summary", {}, `Narzędzia etapu (${list.length})`), el("p", { class: "msg" }, cfg.hint),
    el("div", { class: "stgrid" }, ...list.map((t) => el("button", { class: "stool" + (t.available ? "" : " na"), title: t.description ?? t.title,
      onclick: () => host.openTool(t.id) }, el("b", {}, t.title.split(" — ")[0]), el("small", {}, (t.title.split(" — ")[1] ?? "") + (t.available ? "" : " · wymaga instalacji"))))));
  const h2 = section.querySelector(":scope > h2");
  if (h2) h2.after(box); else section.prepend(box);
}

const STAGE_TAB: Record<StageId, string> = {
  plan: "plan", rozpoznanie: "rozpoznanie", ocena: "ocena", zbieranie: "strona",
  zabezpieczenie: "dowody", weryfikacja: "weryfikacja", analiza: "sprawa", raport: "raport",
};
const COLS: [Column, string][] = [["todo", "Do zrobienia"], ["doing", "W toku"], ["done", "Ustalone"]];
const PIN_KINDS: PinKind[] = ["notatka", "dowod", "url", "osoba", "konto", "domena", "ip", "miejsce", "wynik", "tekst"];
const STAGES: [StageId, string][] = [["plan", "Plan"], ["rozpoznanie", "Rozpoznanie"], ["ocena", "Ocena wstępna"], ["zbieranie", "Zbieranie"],
  ["zabezpieczenie", "Zabezpieczenie"], ["weryfikacja", "Weryfikacja"], ["analiza", "Analiza"], ["raport", "Raport"]];

let board: Board | null = null;
let host: ProcessHost;

async function loadBoard(): Promise<Board> {
  board = await rpc("board.get", {});
  return board;
}

// ------------------------------------------------------------ pasek etapów (nieużywany: etapy są w górnym menu)
export function stageBar(st: BoardStatus): HTMLElement {
  return el("div", { class: "stagebar" }, ...st.stages.map((s, i) =>
    el("button", { class: "stage" + (s.id === st.stage ? " cur" : ""), title: `Przejdź do etapu: ${s.name}`, onclick: () => host.go(STAGE_TAB[s.id]) },
      el("span", { class: "sn" }, String(i)), el("span", { class: "sl" }, s.name), el("span", { class: "sc" }, String(s.n)))));
}

export function markStageNav(st: BoardStatus | null): void {
  document.querySelectorAll<HTMLButtonElement>("nav button[data-stage]").forEach((b) => {
    const s = st?.stages.find((x) => x.id === b.dataset.stage);
    b.classList.toggle("cur", !!st && st.stage === b.dataset.stage);
    const c = b.querySelector(".cnt");
    if (c) c.textContent = s && s.n ? String(s.n) : "";
  });
}

// ------------------------------------------------------------ Tablica
function taskCard(t: Task): HTMLElement {
  const name = STAGES.find(([s]) => s === t.stage)?.[1] ?? t.stage;
  const card = el("div", { class: "task", draggable: "true", "data-id": t.id },
    el("div", { class: "tt" }, t.title),
    el("div", { class: "tm" }, el("span", { class: "chip" }, name), t.tool ? el("span", { class: "chip tool" }, t.tool) : null,
      t.job && t.column === "doing" ? el("span", { class: "chip run" }, "⟳ w toku") : null),
    t.result ? el("div", { class: "tr" }, `→ ${t.result}`) : null,
    t.note ? el("div", { class: "tn" }, t.note) : null,
    el("div", { class: "ta" },
      t.tool && t.column !== "doing" ? el("button", { title: "Uruchom narzędzie zadania w tle", onclick: () => act(() => rpc("task.run", { id: t.id })) }, "Uruchom") : null,
      t.column !== "done" ? el("button", { onclick: () => act(() => rpc("task.update", { id: t.id, column: "done" })) }, "Ustalone") : null,
      el("button", { title: "Usuń zadanie", onclick: () => { if (confirm(`Usunąć zadanie „${t.title}”?`)) void act(() => rpc("task.delete", { id: t.id })); } }, "×")));
  card.addEventListener("dragstart", (e) => { e.dataTransfer?.setData("text/plain", t.id); card.classList.add("drag"); });
  card.addEventListener("dragend", () => card.classList.remove("drag"));
  return card;
}

async function act(f: () => Promise<unknown>): Promise<void> {
  try { await f(); await renderBoard(); } catch (e) { msg("boardMsg", errText(e), "er"); }
}

async function renderBoard(): Promise<void> {
  const b = await loadBoard();
  const st = b.status;
  markStageNav(st);
  $("boardTitle").textContent = st.title;
  $("boardWarn").replaceChildren(...st.warnings.map((w) => el("div", { class: "warn" }, w)));
  const cols = $("boardCols");
  cols.replaceChildren(...COLS.map(([c, label]) => {
    const list = b.tasks.filter((t) => t.column === c);
    const col = el("div", { class: "col", "data-col": c }, el("h3", {}, `${label} `, el("small", {}, String(list.length))), ...list.map(taskCard));
    col.addEventListener("dragover", (e) => { e.preventDefault(); col.classList.add("over"); });
    col.addEventListener("dragleave", () => col.classList.remove("over"));
    col.addEventListener("drop", (e) => {
      e.preventDefault(); col.classList.remove("over");
      const id = e.dataTransfer?.getData("text/plain");
      if (id) void act(() => rpc("task.update", { id, column: c }));
    });
    return col;
  }));
  $("boardPins").replaceChildren(...(b.pins.length ? b.pins.map((p) => el("div", { class: "pin" },
    el("span", { class: "chip" }, p.kind), el("b", {}, p.label),
    p.ref ? (/^https?:\/\//.test(p.ref) ? el("a", { href: p.ref, target: "_blank", rel: "noopener noreferrer" }, p.ref) : el("code", {}, p.ref)) : null,
    el("button", { class: "x", title: "Odepnij", onclick: () => act(() => rpc("pin.delete", { id: p.id })) }, "×"))) : [el("div", { class: "msg" }, "Nic nie przypięto. Przypnij trop, dowód lub notatkę formularzem obok albo z palety Ctrl+K.")]));
  $("boardJobs").replaceChildren(...(st.jobs.length ? st.jobs.map((j) => el("div", {}, `⟳ ${j.tool} · ${j.id}`)) : [el("div", { class: "msg" }, "brak działających narzędzi")]));
  $("boardLog").replaceChildren(...st.log.slice().reverse().map((l) => el("div", { class: "ev" }, el("code", {}, l.ts.slice(11, 19)), ` ${l.action}`)));
}

// ------------------------------------------------------------ Plan
async function renderPlan(): Promise<void> {
  const b = await loadBoard();
  markStageNav(b.status);
  const p = b.plan;
  (document.getElementById("planQ") as HTMLTextAreaElement).value = p.pytania.join("\n");
  inp("planScope").value = p.zakres;
  (document.getElementById("planLimits") as HTMLTextAreaElement).value = p.ograniczenia;
  $("planHyp").replaceChildren(...(p.hipotezy.length ? p.hipotezy.map((h) => {
    const s = el("select", {}, ...["otwarta", "potwierdzona", "obalona"].map((v) => el("option", { value: v, selected: v === h.status }, v)));
    s.addEventListener("change", () => void rpc("plan.hypothesis", { id: h.id, status: s.value as "otwarta" }).then(renderPlan).catch((e) => msg("planMsg", errText(e), "er")));
    return el("div", { class: "hyp" }, s, el("span", {}, h.tekst));
  }) : [el("div", { class: "msg" }, "Brak hipotez.")]));
}

// ------------------------------------------------------------ Rozpoznanie
function suggestList(r: Suggest, box: HTMLElement, onDone: () => void): void {
  box.replaceChildren(
    el("div", { class: "msg" }, `Typ: ${r.types.join(", ") || "nierozpoznany"} · ${r.tools.length} narzędzi`),
    ...r.tools.map((t) => el("div", { class: "sug" },
      el("b", {}, t.tool), el("span", {}, t.title), t.available ? null : el("span", { class: "chip" }, "wymaga instalacji"),
      el("span", { class: "sp" }),
      el("button", { disabled: !t.available, onclick: async () => {
        try {
          const task = await rpc("task.add", { title: `${t.title.split(" — ")[0]}: ${r.value}`, stage: "rozpoznanie", tool: t.tool, input: t.input });
          await rpc("task.run", { id: task.id }); onDone();
        } catch (e) { alert(errText(e)); }
      } }, "Uruchom"),
      el("button", { onclick: async () => {
        try { await rpc("task.add", { title: `${t.title.split(" — ")[0]}: ${r.value}`, stage: "rozpoznanie", tool: t.tool, input: t.input }); onDone(); }
        catch (e) { alert(errText(e)); }
      } }, "Na tablicę"))));
}

// ------------------------------------------------------------ Ocena wstępna
async function renderTriage(): Promise<void> {
  const b = await loadBoard();
  markStageNav(b.status);
  const pending = b.triage.filter((x) => x.status === "do oceny");
  $("triagePending").replaceChildren(...(pending.length ? pending.map((x) => {
    const reason = el("input", { placeholder: "uzasadnienie: istotność, proporcjonalność, prywatność…" }) as HTMLInputElement;
    const decide = (d: "zbierz" | "odrzuć") => void rpc("triage.decide", { id: x.id, decision: d, reason: reason.value })
      .then(renderTriage).catch((e) => msg("triageMsg", errText(e), "er"));
    return el("div", { class: "tri" }, el("div", {}, el("b", {}, x.label), " ",
      /^https?:\/\//.test(x.ref) ? el("a", { href: x.ref, target: "_blank", rel: "noopener noreferrer" }, x.ref) : el("code", {}, x.ref)),
      el("div", { class: "row" }, reason, el("button", { onclick: () => decide("zbierz") }, "Zbierz"), el("button", { onclick: () => decide("odrzuć") }, "Odrzuć")));
  }) : [el("div", { class: "msg" }, "Kolejka pusta. Znaleziska dodasz w etapie Rozpoznanie albo z palety Ctrl+K.")]));
  const done = b.triage.filter((x) => x.status !== "do oceny");
  $("triageDone").replaceChildren(el("tr", {}, el("th", {}, "znalezisko"), el("th", {}, "decyzja"), el("th", {}, "uzasadnienie"), el("th", {}, "czas")),
    ...done.map((x) => el("tr", {}, el("td", {}, x.label), el("td", {}, x.status), el("td", {}, x.reason), el("td", {}, (x.decided ?? "").slice(0, 19)))));
}

// ------------------------------------------------------------ Weryfikacja
async function renderVerify(): Promise<void> {
  const [b, ev] = await Promise.all([loadBoard(), rpc("evidence.list", {})]);
  markStageNav(b.status);
  const g = b.grades;
  const box = $("verifyList");
  box.replaceChildren(...(ev.length ? ev.map((e: Evidence) => {
    const c = b.verify[e.sha256] ?? { source: "", info: "", file: "", content: "", verdict: "w toku" as Verdict, note: "" };
    const s1 = el("select", {}, el("option", { value: "" }, "źródło…"), ...Object.entries(g.source).map(([k, v]) => el("option", { value: k, selected: k === c.source }, `${k} – ${v}`)));
    const s2 = el("select", {}, el("option", { value: "" }, "informacja…"), ...Object.entries(g.info).map(([k, v]) => el("option", { value: k, selected: k === c.info }, `${k} – ${v}`)));
    const vd = el("select", {}, ...["w toku", "zweryfikowany", "odrzucony"].map((v) => el("option", { value: v, selected: v === c.verdict }, v)));
    const fa = el("textarea", { rows: 2, placeholder: "plik: metadane, ślady edycji, zgodność sumy…" }, c.file) as HTMLTextAreaElement;
    const ca = el("textarea", { rows: 2, placeholder: "treść: miejsce, czas, spójność z innymi źródłami…" }, c.content) as HTMLTextAreaElement;
    const save = el("button", { onclick: async () => {
      try {
        await rpc("verify.set", { sha: e.sha256, source: (s1 as HTMLSelectElement).value || undefined, info: (s2 as HTMLSelectElement).value || undefined,
          file: fa.value, content: ca.value, verdict: (vd as HTMLSelectElement).value as Verdict });
        msg("verifyMsg", `Zapisano kartę ${e.sha256.slice(0, 12)}… (LogVault)`, "ok"); await renderVerify();
      } catch (er) { msg("verifyMsg", errText(er), "er"); }
    } }, "Zapisz kartę");
    return el("details", { class: "vcard " + (c.verdict === "zweryfikowany" ? "ok" : c.verdict === "odrzucony" ? "rej" : "") },
      el("summary", {}, el("b", {}, e.original_name), " ", el("code", {}, e.sha256.slice(0, 16) + "…"), " ",
        el("span", { class: "chip" }, (c.source || "?") + (c.info || "?")), " ", el("span", { class: "chip" }, b.verify[e.sha256] ? c.verdict : "brak karty")),
      el("div", { class: "row" }, s1, s2, vd), el("div", { class: "row" }, fa), el("div", { class: "row" }, ca), el("div", { class: "row" }, save,
        el("span", { class: "msg" }, e.source ? `źródło: ${e.source}` : "")));
  }) : [el("div", { class: "msg" }, "Brak dowodów w sprawie.")]));
}

// ------------------------------------------------------------ paleta Ctrl+K
function openPalette(): void {
  const dlg = $("palette") as HTMLDialogElement;
  inp("palIn").value = "";
  $("palOut").replaceChildren(el("div", { class: "msg" }, "Wklej trop (e-mail, domena, login, telefon, URL, IP, współrzędne) i naciśnij Enter."));
  dlg.showModal();
  inp("palIn").focus();
}

async function paletteRun(): Promise<void> {
  const v = inp("palIn").value.trim();
  if (!v) return;
  const out = $("palOut");
  try {
    const r = await rpc("suggest", { value: v });
    const extra = el("div", { class: "row" },
      el("button", { onclick: async () => { await rpc("triage.add", { ref: v, source: "paleta" }); out.prepend(el("div", { class: "msg ok" }, "Dodano do oceny wstępnej.")); } }, "Do oceny wstępnej"),
      el("button", { onclick: async () => { await rpc("pin.add", { kind: guessPin(r.types), label: v, ref: v }); out.prepend(el("div", { class: "msg ok" }, "Przypięto do tablicy.")); } }, "Przypnij"),
      el("button", { onclick: async () => { await rpc("note.journal", { text: v }); out.prepend(el("div", { class: "msg ok" }, "Zapisano w dzienniku dnia.")); } }, "Do dziennika"));
    const list = el("div", {});
    suggestList(r, list, () => { out.prepend(el("div", { class: "msg ok" }, "Zadanie na tablicy.")); if (host.isCurrent("tablica")) void renderBoard(); });
    out.replaceChildren(extra, list);
  } catch (e) { out.replaceChildren(el("div", { class: "msg er" }, errText(e))); }
}

function guessPin(types: string[]): PinKind {
  const m: Record<string, PinKind> = { email: "konto", login: "konto", domena: "domena", ip: "ip", url: "url", wspolrzedne: "miejsce", telefon: "osoba" };
  return m[types[0] ?? ""] ?? "tekst";
}

// ------------------------------------------------------------ rejestracja
export function setupProcess(h: ProcessHost): void {
  host = h;
  h.register("tablica", renderBoard);
  h.register("plan", renderPlan);
  h.register("ocena", renderTriage);
  h.register("weryfikacja", renderVerify);
  h.register("rozpoznanie", async () => { markStageNav((await loadBoard()).status); });
  h.register("raport", async () => {
    const st = await rpc("board.status", {});
    markStageNav(st);
    $("reportWarn").replaceChildren(...(st.warnings.length ? st.warnings.map((w) => el("div", { class: "warn" }, w)) : [el("div", { class: "msg ok" }, "Brak ostrzeżeń metodologicznych.")]));
  });

  sel("taskStage").replaceChildren(...STAGES.map(([s, n], i) => el("option", { value: s, selected: s === "rozpoznanie" }, `${i} ${n}`)));
  sel("pinKind").replaceChildren(...PIN_KINDS.map((k) => el("option", { value: k }, k)));
  btn("taskAddBtn").addEventListener("click", () => {
    const title = inp("taskTitle").value.trim();
    if (!title) return;
    void act(async () => { await rpc("task.add", { title, stage: sel("taskStage").value as StageId }); inp("taskTitle").value = ""; });
  });
  inp("taskTitle").addEventListener("keydown", (e) => { if (e.key === "Enter") btn("taskAddBtn").click(); });
  btn("pinAddBtn").addEventListener("click", () => {
    const label = inp("pinLabel").value.trim();
    if (!label) return;
    void act(async () => { await rpc("pin.add", { kind: sel("pinKind").value as PinKind, label, ref: inp("pinRef").value.trim() }); inp("pinLabel").value = ""; inp("pinRef").value = ""; });
  });

  btn("planSaveBtn").addEventListener("click", async () => {
    try {
      await rpc("plan.set", { pytania: (document.getElementById("planQ") as HTMLTextAreaElement).value.split("\n"), zakres: inp("planScope").value,
        ograniczenia: (document.getElementById("planLimits") as HTMLTextAreaElement).value });
      msg("planMsg", "Zapisano plan (LogVault).", "ok"); await renderPlan();
    } catch (e) { msg("planMsg", errText(e), "er"); }
  });
  btn("planHypBtn").addEventListener("click", async () => {
    const t = inp("planHypIn").value.trim();
    if (!t) return;
    try { await rpc("plan.set", { hipoteza: t }); inp("planHypIn").value = ""; await renderPlan(); } catch (e) { msg("planMsg", errText(e), "er"); }
  });

  const recon = async () => {
    const v = inp("reconIn").value.trim();
    if (!v) return;
    try { suggestList(await rpc("suggest", { value: v }), $("reconOut"), () => msg("reconMsg", "Zadanie na tablicy.", "ok")); }
    catch (e) { msg("reconMsg", errText(e), "er"); }
  };
  btn("reconBtn").addEventListener("click", () => void recon());
  inp("reconIn").addEventListener("keydown", (e) => { if (e.key === "Enter") void recon(); });
  btn("reconTriageBtn").addEventListener("click", async () => {
    const v = inp("reconIn").value.trim();
    if (!v) return;
    try { await rpc("triage.add", { ref: v, source: "rozpoznanie" }); msg("reconMsg", "Dodano do oceny wstępnej.", "ok"); } catch (e) { msg("reconMsg", errText(e), "er"); }
  });
  btn("triageAddBtn").addEventListener("click", async () => {
    const v = inp("triageIn").value.trim();
    if (!v) return;
    try { await rpc("triage.add", { ref: v, label: inp("triageLabel").value.trim(), source: "ręcznie" }); inp("triageIn").value = ""; inp("triageLabel").value = ""; await renderTriage(); }
    catch (e) { msg("triageMsg", errText(e), "er"); }
  });
  btn("reportBtn").addEventListener("click", async () => {
    msg("reportMsg", "Generuję raport…");
    try { const r = await rpc("report.build", {}); msg("reportMsg", `Raport gotowy: ${r.out}\\raport.html`, "ok"); }
    catch (e) { msg("reportMsg", errText(e), "er"); }
  });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); }
  });
  btn("palBtn").addEventListener("click", openPalette);
  btn("palClose").addEventListener("click", () => ($("palette") as HTMLDialogElement).close());
  inp("palIn").addEventListener("keydown", (e) => { if (e.key === "Enter") void paletteRun(); });

  setInterval(() => { if (host.isCurrent("tablica")) void renderBoard().catch(() => undefined); }, 5000);
}
