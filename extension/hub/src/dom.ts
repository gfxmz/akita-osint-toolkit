// DOM and RPC helpers for the extension pages.
import type { Api, FileB64, Method, RpcReply } from "./types";

export async function rpc<M extends Method>(method: M, params: Api[M][0], timeoutMs?: number): Promise<Api[M][1]> {
  const r = (await browser.runtime.sendMessage({ type: "rpc", method, params, timeoutMs })) as RpcReply | undefined;
  if (!r) throw new Error("No reply from the extension background script");
  if (!r.ok) throw new Error(r.error);
  return r.result as Api[M][1];
}

function need<T extends HTMLElement>(id: string, ctor: { new (): T; prototype: T }): T {
  const e = document.getElementById(id);
  if (!(e instanceof ctor)) throw new Error(`Missing element #${id} (${ctor.name})`);
  return e;
}
export const $ = (id: string): HTMLElement => need(id, HTMLElement);
export const inp = (id: string): HTMLInputElement => need(id, HTMLInputElement);
export const sel = (id: string): HTMLSelectElement => need(id, HTMLSelectElement);
export const area = (id: string): HTMLTextAreaElement => need(id, HTMLTextAreaElement);
export const btn = (id: string): HTMLButtonElement => need(id, HTMLButtonElement);
export const tbl = (id: string): HTMLTableElement => need(id, HTMLTableElement);

type Child = Node | string | number | null | undefined;
type Props = Record<string, string | number | boolean | ((e: Event) => void) | undefined>;

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Props = {}, ...kids: Child[]): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === false) continue;
    if (k === "class") e.className = String(v);
    else if (typeof v === "function") e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : String(v));
  }
  for (const k of kids) e.append(k instanceof Node ? k : document.createTextNode(k == null ? "" : String(k)));
  return e;
}

export type Col<T> = [keyof T & string, string];
export function fillTable<T extends object>(table: HTMLTableElement, rows: T[], cols: Col<T>[], cls: Partial<Record<keyof T, string>> = {}): void {
  table.replaceChildren(el("tr", {}, ...cols.map(([, label]) => el("th", {}, label))));
  for (const r of rows) {
    table.append(el("tr", {}, ...cols.map(([k]) => el("td", { class: cls[k] ?? "" }, (r[k] as unknown as Child) ?? ""))));
  }
  if (!rows.length) table.append(el("tr", {}, el("td", { colspan: cols.length }, "no data")));
}

export function msg(id: string, text: string, kind: "" | "ok" | "er" = ""): void {
  const m = $(id);
  m.textContent = text;
  m.className = "msg " + kind;
}

export const fmtSize = (n: number): string =>
  n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : n > 1024 ? (n / 1024).toFixed(1) + " kB" : n + " B";

export const errText = (e: unknown): string => (e instanceof Error ? e.message : String(e));

export function bytesToB64(buf: Uint8Array): string {
  let s = "";
  for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return btoa(s);
}
export async function fileToB64(f: File): Promise<FileB64> {
  return { name: f.name, data_b64: bytesToB64(new Uint8Array(await f.arrayBuffer())) };
}

export function download(name: string, data: string, type: string): void {
  const a = el("a", { href: URL.createObjectURL(new Blob([data], { type })), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
