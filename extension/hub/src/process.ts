// Investigation process in the hub: Board, Berkeley Protocol stages and the Ctrl+K palette.
// Data and logic live in the engine (akita.board) - the same as in the CLI: akita status / board / task / plan / triage / verify / suggest.
import { helpButton, searchDocs } from "./docs";
import { $, btn, el, errText, inp, msg, rpc, sel } from "./dom";
import type { Board, BoardStatus, Column, Evidence, Hypothesis, PinKind, StageId, Suggest, Task, Verdict } from "./types";

export interface ProcessHost {
  register(tab: string, loader: () => Promise<void>): void;
  isCurrent(tab: string): boolean;
  go(tab: string): void;
  openTool(id: string): void;
}

// Tools assigned to stages (top bar). Order = suggested order of use.
const STAGE_TOOLS: Record<string, { hint: string; tools: string[] }> = {
  plan: { hint: "Review of literature and earlier findings before formulating questions.", tools: ["slr-oa", "slr-metadata", "slr-snowball", "multisearch"] },
  recon: { hint: "Search and monitoring: people, accounts, domains, infrastructure, places.",
    tools: ["multisearch", "maigret", "sherlock", "user-scanner", "linkook", "holehe", "socialscan", "ignorant", "phonescope", "mailscope", "permutator",
      "translit", "dns", "rdap", "crtsh", "puncia", "dnstwist", "ipscope", "registrypl", "corpscope", "geoquery", "eter", "radar", "ais", "spectrum",
      "onionsearch", "nitter", "telegram-crawl", "tg-phone", "bazar"] },
  triage: { hint: "Quick preview before deciding to collect: is the page safe and relevant?", tools: ["safecheck", "headers", "linkscope", "trafilatura"] },
  collection: { hint: "Downloading and preserving material. Screenshots and PageLab: context menu on the page.",
    tools: ["linkscope", "trafilatura", "waymore", "gallery-dl", "videolab", "telegram-fetch", "nitter", "markitdown", "headers", "socid"] },
  preservation: { hint: "SHA-256 hashes and LogVault work automatically. RFC 3161 timestamp: LogVault → RFC 3161 timestamp.", tools: ["filelab"] },
  verification: { hint: "Source, file, content: metadata, time, place, consistency.",
    tools: ["filelab", "lenslab", "factlab", "timelab", "gnomon", "shadowfinder", "raylab", "geoconvert", "stamp", "safecheck", "traceroute"] },
  analysis: { hint: "Relations, patterns, flows, networks.", tools: ["chainlab", "patternlab", "telegram-network", "corpscope", "guardian", "linkook", "geoquery"] },
  report: { hint: "Case report with the course of the investigation.", tools: ["report"] },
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
    el("summary", {}, `Stage tools (${list.length})`), el("p", { class: "msg" }, cfg.hint),
    el("div", { class: "stgrid" }, ...list.map((t) => el("button", { class: "stool" + (t.available ? "" : " na"), title: t.description ?? t.title,
      onclick: () => host.openTool(t.id) }, el("b", {}, t.title.split(" — ")[0]), el("small", {}, (t.title.split(" — ")[1] ?? "") + (t.available ? "" : " · requires installation"))))));
  const h2 = section.querySelector(":scope > h2");
  if (h2 && !h2.querySelector(".help")) h2.append(" ", helpButton("process/" + stage, "Documentation of this stage"));
  if (h2) h2.after(box); else section.prepend(box);
}

const STAGE_TAB: Record<StageId, string> = {
  plan: "plan", recon: "recon", triage: "triage", collection: "page",
  preservation: "evidence", verification: "verification", analysis: "case", report: "report",
};
const COLS: [Column, string][] = [["todo", "To do"], ["doing", "In progress"], ["done", "Established"]];
const PIN_KINDS: PinKind[] = ["note", "evidence", "url", "person", "account", "domain", "ip", "place", "result", "text"];
const STAGES: [StageId, string][] = [["plan", "Plan"], ["recon", "Reconnaissance"], ["triage", "Triage"], ["collection", "Collection"],
  ["preservation", "Preservation"], ["verification", "Verification"], ["analysis", "Analysis"], ["report", "Report"]];
const HYP_STATUS: Hypothesis["status"][] = ["open", "confirmed", "refuted"];
const VERDICTS: Verdict[] = ["in progress", "verified", "rejected"];

let board: Board | null = null;
let host: ProcessHost;

async function loadBoard(): Promise<Board> {
  board = await rpc("board.get", {});
  return board;
}

// ------------------------------------------------------------ stage bar (unused: stages are in the top menu)
export function stageBar(st: BoardStatus): HTMLElement {
  return el("div", { class: "stagebar" }, ...st.stages.map((s, i) =>
    el("button", { class: "stage" + (s.id === st.stage ? " cur" : ""), title: `Go to stage: ${s.name}`, onclick: () => host.go(STAGE_TAB[s.id]) },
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

// ------------------------------------------------------------ Board
function taskCard(t: Task): HTMLElement {
  const name = STAGES.find(([s]) => s === t.stage)?.[1] ?? t.stage;
  const card = el("div", { class: "task", draggable: "true", "data-id": t.id },
    el("div", { class: "tt" }, t.title),
    el("div", { class: "tm" }, el("span", { class: "chip" }, name), t.tool ? el("span", { class: "chip tool" }, t.tool) : null,
      t.job && t.column === "doing" ? el("span", { class: "chip run" }, "⟳ running") : null),
    t.result ? el("div", { class: "tr" }, `→ ${t.result}`) : null,
    t.note ? el("div", { class: "tn" }, t.note) : null,
    el("div", { class: "ta" },
      t.tool && t.column !== "doing" ? el("button", { title: "Run the task's tool in the background", onclick: () => act(() => rpc("task.run", { id: t.id })) }, "Run") : null,
      t.column !== "done" ? el("button", { onclick: () => act(() => rpc("task.update", { id: t.id, column: "done" })) }, "Established") : null,
      el("button", { title: "Delete task", onclick: () => { if (confirm(`Delete task "${t.title}"?`)) void act(() => rpc("task.delete", { id: t.id })); } }, "×")));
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
    el("button", { class: "x", title: "Unpin", onclick: () => act(() => rpc("pin.delete", { id: p.id })) }, "×"))) : [el("div", { class: "msg" }, "Nothing pinned. Pin a lead, evidence or a note with the form beside or from the Ctrl+K palette.")]));
  $("boardJobs").replaceChildren(...(st.jobs.length ? st.jobs.map((j) => el("div", {}, `⟳ ${j.tool} · ${j.id}`)) : [el("div", { class: "msg" }, "no running tools")]));
  $("boardLog").replaceChildren(...st.log.slice().reverse().map((l) => el("div", { class: "ev" }, el("code", {}, l.ts.slice(11, 19)), ` ${l.action}`)));
}

// ------------------------------------------------------------ Plan
async function renderPlan(): Promise<void> {
  const b = await loadBoard();
  markStageNav(b.status);
  const p = b.plan;
  (document.getElementById("planQ") as HTMLTextAreaElement).value = p.questions.join("\n");
  inp("planScope").value = p.scope;
  (document.getElementById("planLimits") as HTMLTextAreaElement).value = p.limits;
  $("planHyp").replaceChildren(...(p.hypotheses.length ? p.hypotheses.map((h) => {
    const s = el("select", {}, ...HYP_STATUS.map((v) => el("option", { value: v, selected: v === h.status }, v)));
    s.addEventListener("change", () => void rpc("plan.hypothesis", { id: h.id, status: s.value as Hypothesis["status"] }).then(renderPlan).catch((e) => msg("planMsg", errText(e), "er")));
    return el("div", { class: "hyp" }, s, el("span", {}, h.text));
  }) : [el("div", { class: "msg" }, "No hypotheses.")]));
}

// ------------------------------------------------------------ Reconnaissance
function suggestList(r: Suggest, box: HTMLElement, onDone: () => void): void {
  box.replaceChildren(
    el("div", { class: "msg" }, `Type: ${r.types.join(", ") || "not recognised"} · ${r.tools.length} tools`),
    ...r.tools.map((t) => el("div", { class: "sug" },
      el("b", {}, t.tool), el("span", {}, t.title), t.available ? null : el("span", { class: "chip" }, "requires installation"),
      el("span", { class: "sp" }),
      el("button", { disabled: !t.available, onclick: async () => {
        try {
          const task = await rpc("task.add", { title: `${t.title.split(" — ")[0]}: ${r.value}`, stage: "recon", tool: t.tool, input: t.input });
          await rpc("task.run", { id: task.id }); onDone();
        } catch (e) { alert(errText(e)); }
      } }, "Run"),
      el("button", { onclick: async () => {
        try { await rpc("task.add", { title: `${t.title.split(" — ")[0]}: ${r.value}`, stage: "recon", tool: t.tool, input: t.input }); onDone(); }
        catch (e) { alert(errText(e)); }
      } }, "To board"))));
}

// ------------------------------------------------------------ Triage
async function renderTriage(): Promise<void> {
  const b = await loadBoard();
  markStageNav(b.status);
  const pending = b.triage.filter((x) => x.status === "pending");
  $("triagePending").replaceChildren(...(pending.length ? pending.map((x) => {
    const reason = el("input", { placeholder: "reason: relevance, proportionality, privacy…" }) as HTMLInputElement;
    const decide = (d: "collect" | "reject") => void rpc("triage.decide", { id: x.id, decision: d, reason: reason.value })
      .then(renderTriage).catch((e) => msg("triageMsg", errText(e), "er"));
    return el("div", { class: "tri" }, el("div", {}, el("b", {}, x.label), " ",
      /^https?:\/\//.test(x.ref) ? el("a", { href: x.ref, target: "_blank", rel: "noopener noreferrer" }, x.ref) : el("code", {}, x.ref)),
      el("div", { class: "row" }, reason, el("button", { onclick: () => decide("collect") }, "Collect"), el("button", { onclick: () => decide("reject") }, "Reject")));
  }) : [el("div", { class: "msg" }, "Queue empty. Add finds in the Reconnaissance stage or from the Ctrl+K palette.")]));
  const done = b.triage.filter((x) => x.status !== "pending");
  $("triageDone").replaceChildren(el("tr", {}, el("th", {}, "find"), el("th", {}, "decision"), el("th", {}, "reason"), el("th", {}, "time")),
    ...done.map((x) => el("tr", {}, el("td", {}, x.label), el("td", {}, x.status), el("td", {}, x.reason), el("td", {}, (x.decided ?? "").slice(0, 19)))));
}

// ------------------------------------------------------------ Verification
async function renderVerify(): Promise<void> {
  const [b, ev] = await Promise.all([loadBoard(), rpc("evidence.list", {})]);
  markStageNav(b.status);
  const g = b.grades;
  const box = $("verifyList");
  box.replaceChildren(...(ev.length ? ev.map((e: Evidence) => {
    const c = b.verify[e.sha256] ?? { source: "", info: "", file: "", content: "", verdict: "in progress" as Verdict, note: "" };
    const s1 = el("select", {}, el("option", { value: "" }, "source…"), ...Object.entries(g.source).map(([k, v]) => el("option", { value: k, selected: k === c.source }, `${k} – ${v}`)));
    const s2 = el("select", {}, el("option", { value: "" }, "information…"), ...Object.entries(g.info).map(([k, v]) => el("option", { value: k, selected: k === c.info }, `${k} – ${v}`)));
    const vd = el("select", {}, ...VERDICTS.map((v) => el("option", { value: v, selected: v === c.verdict }, v)));
    const fa = el("textarea", { rows: 2, placeholder: "file: metadata, editing traces, hash match…" }, c.file) as HTMLTextAreaElement;
    const ca = el("textarea", { rows: 2, placeholder: "content: place, time, consistency with other sources…" }, c.content) as HTMLTextAreaElement;
    const save = el("button", { onclick: async () => {
      try {
        await rpc("verify.set", { sha: e.sha256, source: (s1 as HTMLSelectElement).value || undefined, info: (s2 as HTMLSelectElement).value || undefined,
          file: fa.value, content: ca.value, verdict: (vd as HTMLSelectElement).value as Verdict });
        msg("verifyMsg", `Saved card ${e.sha256.slice(0, 12)}… (LogVault)`, "ok"); await renderVerify();
      } catch (er) { msg("verifyMsg", errText(er), "er"); }
    } }, "Save card");
    return el("details", { class: "vcard " + (c.verdict === "verified" ? "ok" : c.verdict === "rejected" ? "rej" : "") },
      el("summary", {}, el("b", {}, e.original_name), " ", el("code", {}, e.sha256.slice(0, 16) + "…"), " ",
        el("span", { class: "chip" }, (c.source || "?") + (c.info || "?")), " ", el("span", { class: "chip" }, b.verify[e.sha256] ? c.verdict : "no card")),
      el("div", { class: "row" }, s1, s2, vd), el("div", { class: "row" }, fa), el("div", { class: "row" }, ca), el("div", { class: "row" }, save,
        el("span", { class: "msg" }, e.source ? `source: ${e.source}` : "")));
  }) : [el("div", { class: "msg" }, "No evidence in the case.")]));
}

// ------------------------------------------------------------ Ctrl+K palette
function openPalette(): void {
  const dlg = $("palette") as HTMLDialogElement;
  inp("palIn").value = "";
  $("palOut").replaceChildren(el("div", { class: "msg" }, "Paste a lead (e-mail, domain, login, phone, URL, IP, coordinates) and press Enter."));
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
      el("button", { onclick: async () => { await rpc("triage.add", { ref: v, source: "palette" }); out.prepend(el("div", { class: "msg ok" }, "Added to triage.")); } }, "Send to triage"),
      el("button", { onclick: async () => { await rpc("pin.add", { kind: guessPin(r.types), label: v, ref: v }); out.prepend(el("div", { class: "msg ok" }, "Pinned to the board.")); } }, "Pin"),
      el("button", { onclick: async () => { await rpc("note.journal", { text: v }); out.prepend(el("div", { class: "msg ok" }, "Saved in today's journal.")); } }, "To journal"));
    const list = el("div", {});
    suggestList(r, list, () => { out.prepend(el("div", { class: "msg ok" }, "Task on the board.")); if (host.isCurrent("board")) void renderBoard(); });
    out.replaceChildren(extra, list, await docsGroup(v));
  } catch (e) { out.replaceChildren(el("div", { class: "msg er" }, errText(e)), await docsGroup(v)); }
}

async function docsGroup(q: string): Promise<HTMLElement> {
  const r = await searchDocs(q, 5).catch(() => []);
  if (!r.length) return el("div", {});
  const close = (): void => ($("palette") as HTMLDialogElement).close();
  return el("div", { class: "paldocs" }, el("h4", {}, "Docs"),
    ...r.map((x) => el("a", { href: "#docs/" + x.path, onclick: close }, el("b", {}, x.title), " ", el("small", {}, x.path))));
}

function guessPin(types: string[]): PinKind {
  const m: Record<string, PinKind> = { email: "account", login: "account", domain: "domain", ip: "ip", url: "url", coords: "place", phone: "person" };
  return m[types[0] ?? ""] ?? "text";
}

// ------------------------------------------------------------ registration
export function setupProcess(h: ProcessHost): void {
  host = h;
  h.register("board", renderBoard);
  h.register("plan", renderPlan);
  h.register("triage", renderTriage);
  h.register("verification", renderVerify);
  h.register("recon", async () => { markStageNav((await loadBoard()).status); });
  h.register("report", async () => {
    const st = await rpc("board.status", {});
    markStageNav(st);
    $("reportWarn").replaceChildren(...(st.warnings.length ? st.warnings.map((w) => el("div", { class: "warn" }, w)) : [el("div", { class: "msg ok" }, "No methodological warnings.")]));
  });

  sel("taskStage").replaceChildren(...STAGES.map(([s, n], i) => el("option", { value: s, selected: s === "recon" }, `${i} ${n}`)));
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
      await rpc("plan.set", { questions: (document.getElementById("planQ") as HTMLTextAreaElement).value.split("\n"), scope: inp("planScope").value,
        limits: (document.getElementById("planLimits") as HTMLTextAreaElement).value });
      msg("planMsg", "Plan saved (LogVault).", "ok"); await renderPlan();
    } catch (e) { msg("planMsg", errText(e), "er"); }
  });
  btn("planHypBtn").addEventListener("click", async () => {
    const t = inp("planHypIn").value.trim();
    if (!t) return;
    try { await rpc("plan.set", { hypothesis: t }); inp("planHypIn").value = ""; await renderPlan(); } catch (e) { msg("planMsg", errText(e), "er"); }
  });

  const recon = async () => {
    const v = inp("reconIn").value.trim();
    if (!v) return;
    try { suggestList(await rpc("suggest", { value: v }), $("reconOut"), () => msg("reconMsg", "Task on the board.", "ok")); }
    catch (e) { msg("reconMsg", errText(e), "er"); }
  };
  btn("reconBtn").addEventListener("click", () => void recon());
  inp("reconIn").addEventListener("keydown", (e) => { if (e.key === "Enter") void recon(); });
  btn("reconTriageBtn").addEventListener("click", async () => {
    const v = inp("reconIn").value.trim();
    if (!v) return;
    try { await rpc("triage.add", { ref: v, source: "recon" }); msg("reconMsg", "Added to triage.", "ok"); } catch (e) { msg("reconMsg", errText(e), "er"); }
  });
  btn("triageAddBtn").addEventListener("click", async () => {
    const v = inp("triageIn").value.trim();
    if (!v) return;
    try { await rpc("triage.add", { ref: v, label: inp("triageLabel").value.trim(), source: "manual" }); inp("triageIn").value = ""; inp("triageLabel").value = ""; await renderTriage(); }
    catch (e) { msg("triageMsg", errText(e), "er"); }
  });
  btn("reportBtn").addEventListener("click", async () => {
    msg("reportMsg", "Generating report…");
    try { const r = await rpc("report.build", {}); msg("reportMsg", `Report ready: ${r.out}\\report.html`, "ok"); }
    catch (e) { msg("reportMsg", errText(e), "er"); }
  });

  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openPalette(); }
  });
  btn("palBtn").addEventListener("click", openPalette);
  btn("palClose").addEventListener("click", () => ($("palette") as HTMLDialogElement).close());
  inp("palIn").addEventListener("keydown", (e) => { if (e.key === "Enter") void paletteRun(); });

  setInterval(() => { if (host.isCurrent("board")) void renderBoard().catch(() => undefined); }, 5000);
}
