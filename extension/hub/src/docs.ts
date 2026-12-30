// Documentation tab (#docs): offline Markdown from the extension package (built by tools/build_docs.py).
// Layout: section tree | content | page headings; breadcrumb on top; full-text search; "?" context help.
import { el } from "./dom";
import { renderInto, slug } from "./md";

export interface DocPage { path: string; title: string; headings: { level: number; text: string; anchor: string }[]; text: string }
interface TocItem { path: string; title: string; children?: TocItem[] }
interface Toc { version: string; generated: string; home: string | null; sections: { key: string; title: string; items: TocItem[] }[] }
export interface DocsHost { openTool: (id: string) => void; openStage: (stage: string) => void; setHash: (h: string) => void }

let toc: Toc | null = null;
let index: DocPage[] | null = null;
let host: DocsHost;
let currentPath = "";
const SECTION_TITLE: Record<string, string> = {};

const url = (p: string): string => browser.runtime.getURL("docs/" + p);

async function load(): Promise<void> {
  if (toc && index) return;
  toc = (await (await fetch(url("docs-toc.json"))).json()) as Toc;
  index = (await (await fetch(url("docs-index.json"))).json()) as DocPage[];
  for (const s of toc.sections) SECTION_TITLE[s.key] = s.title;
}

/** Resolve a relative link of the page `from` to a docs path (without .md) and anchor. */
export function resolveLink(from: string, target: string): { path: string; anchor: string } {
  const [file = "", anchor = ""] = target.split("#");
  if (!file) return { path: from, anchor };
  const parts = from.split("/").slice(0, -1);
  for (const seg of file.replace(/\.md$/, "").split("/")) {
    if (seg === "..") parts.pop(); else if (seg && seg !== ".") parts.push(seg);
  }
  return { path: parts.join("/"), anchor };
}

export async function searchDocs(q: string, limit = 12): Promise<(DocPage & { score: number; fragment: string })[]> {
  await load();
  const words = q.toLowerCase().split(/\W+/u).filter((w) => w.length > 1);
  if (!words.length || !index) return [];
  const res = [];
  for (const p of index) {
    const t = p.title.toLowerCase();
    const low = p.text.toLowerCase();
    const heads = p.headings.map((h) => h.text.toLowerCase()).join(" ");
    if (!words.every((w) => low.includes(w) || t.includes(w))) continue;
    let score = 0;
    for (const w of words) score += (t.includes(w) ? 10 : 0) + (heads.includes(w) ? 4 : 0) + Math.min(low.split(w).length - 1, 5);
    if (low.includes(q.toLowerCase())) score += 5;
    const i = Math.max(low.indexOf(words[0] ?? ""), 0);
    res.push({ ...p, score, fragment: (i > 60 ? "…" : "") + p.text.slice(Math.max(0, i - 60), i + 120) + "…" });
  }
  return res.sort((a, b) => b.score - a.score || a.path.localeCompare(b.path)).slice(0, limit);
}

function highlight(text: string, q: string): (string | HTMLElement)[] {
  const words = q.toLowerCase().split(/\W+/u).filter((w) => w.length > 1);
  if (!words.length) return [text];
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "giu");
  return text.split(re).map((part, i) => (i % 2 ? el("mark", {}, part) : part));
}

function treeNode(it: TocItem): HTMLElement {
  const a = el("a", { href: "#docs/" + it.path, "data-path": it.path, class: it.path === currentPath ? "on" : "" }, it.title);
  if (!it.children?.length) return el("li", {}, a);
  const open = currentPath.startsWith(it.path + "/");
  return el("li", {}, el("details", { open }, el("summary", {}, it.title), el("ul", {}, ...it.children.map(treeNode))));
}

function renderTree(box: HTMLElement): void {
  if (!toc) return;
  box.replaceChildren(...toc.sections.map((s) => {
    const open = currentPath.startsWith(s.key + "/") || !currentPath.includes("/");
    return el("details", { class: "docsec", open }, el("summary", {}, s.title), el("ul", {}, ...s.items.map(treeNode)));
  }));
}

function renderResults(box: HTMLElement, q: string): void {
  void searchDocs(q).then((r) => {
    box.replaceChildren(...(r.length ? r.map((x, i) => el("a", { class: "dres" + (i === 0 ? " sel" : ""), href: "#docs/" + x.path },
      el("b", {}, ...highlight(x.title, q)), el("small", {}, x.path), el("span", {}, ...highlight(x.fragment, q))))
      : [el("div", { class: "msg" }, "No results.")]));
  });
}

function decorate(content: HTMLElement): void {
  content.querySelectorAll("pre").forEach((pre) => {
    const b = el("button", { class: "copy", title: "Copy" }, "Copy");
    b.addEventListener("click", () => { void navigator.clipboard.writeText(pre.textContent ?? "").then(() => { b.textContent = "Copied"; }); });
    pre.prepend(b);
  });
  content.querySelectorAll<HTMLAnchorElement>("a[href^='akita:']").forEach((a) => {
    const [, kind, id = ""] = a.getAttribute("href")?.match(/^akita:(tool|stage)\/(.+)$/) ?? [];
    a.href = "#";
    a.addEventListener("click", (e) => { e.preventDefault(); if (kind === "tool") host.openTool(id); else if (kind === "stage") host.openStage(id); });
  });
}

/** Open a page; `target` = "path" or "path#anchor". */
export async function openDoc(target: string): Promise<void> {
  await load();
  const [p0 = "", anchor = ""] = target.split("#");
  const path = p0 || toc?.home || "index";
  const page = index?.find((x) => x.path === path);
  const root = document.getElementById("docs");
  if (!root || !toc) return;
  currentPath = page ? path : "index";
  host.setHash("docs/" + currentPath + (anchor ? "#" + anchor : ""));
  const content = root.querySelector<HTMLElement>(".doccontent")!;
  if (!page) {
    content.replaceChildren(el("h1", {}, "Page not found"), el("p", {}, `No documentation page "${path}". `,
      el("a", { href: "#docs/index" }, "Documentation home")));
  } else {
    const md = await (await fetch(url(path + ".md"))).text();
    renderInto(content, md, {
      link: (t) => {
        if (t.startsWith("akita:")) return t;
        const r = resolveLink(path, t);
        return "#docs/" + r.path + (r.anchor ? "#" + r.anchor : "");
      },
      image: (src) => url(resolveLink(path, src).path),
    });
    decorate(content);
    const tool = path.match(/^reference\/tools\/(.+)$/)?.[1];
    const stage = path.match(/^process\/(.+)$/)?.[1];
    const act = tool ? el("button", { onclick: () => host.openTool(tool) }, "Open tool")
      : stage ? el("button", { onclick: () => host.openStage(stage) }, "Go to stage") : null;
    if (act) content.querySelector("h1")?.after(el("div", { class: "row" }, act));
    content.append(el("footer", { class: "docfoot" }, `AKITA ${toc.version} · documentation generated ${toc.generated} · `,
      el("span", { class: "msg" }, "docs/" + path + ".md")));
  }
  const crumbs = currentPath.split("/");
  root.querySelector(".doccrumb")!.replaceChildren(el("a", { href: "#docs/index" }, "Documentation"),
    ...crumbs.slice(0, -1).map((c) => ` › ${SECTION_TITLE[c] ?? c}`), crumbs.length > 1 ? ` › ${page?.title ?? ""}` : "");
  root.querySelector(".doctoc")!.replaceChildren(el("h4", {}, "On this page"),
    ...(page?.headings ?? []).map((h) => el("a", { href: `#docs/${currentPath}#${h.anchor}`, class: "l" + h.level }, h.text)));
  renderTree(root.querySelector(".doctree")!);
  const anchorEl = anchor ? document.getElementById(slug(anchor)) ?? document.getElementById(anchor) : null;
  if (anchorEl) anchorEl.scrollIntoView(); else content.scrollTo?.(0, 0);
}

/** Small "?" button that opens a documentation page. */
export function helpButton(path: string, title = "Documentation"): HTMLButtonElement {
  return el("button", { class: "help", title, onclick: (e: Event) => { e.stopPropagation(); location.hash = "docs/" + path; } }, "?");
}

export function setupDocs(h: DocsHost): void {
  host = h;
  const root = document.getElementById("docs");
  if (!root) return;
  const q = root.querySelector<HTMLInputElement>(".docsearch")!;
  const res = root.querySelector<HTMLElement>(".docresults")!;
  q.addEventListener("input", () => { res.hidden = !q.value.trim(); if (q.value.trim()) renderResults(res, q.value); });
  q.addEventListener("keydown", (e) => {
    const items = Array.from(res.querySelectorAll<HTMLAnchorElement>(".dres"));
    const i = items.findIndex((x) => x.classList.contains("sel"));
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const n = Math.min(Math.max(i + (e.key === "ArrowDown" ? 1 : -1), 0), items.length - 1);
      items.forEach((x, k) => x.classList.toggle("sel", k === n));
      items[n]?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && items[Math.max(i, 0)]) { location.hash = items[Math.max(i, 0)]!.getAttribute("href")!.slice(1); q.value = ""; res.hidden = true; }
    else if (e.key === "Escape") { q.value = ""; res.hidden = true; }
  });
  res.addEventListener("click", () => { q.value = ""; res.hidden = true; });
}
