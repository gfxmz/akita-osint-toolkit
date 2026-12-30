// Minimal, safe Markdown renderer: HTML escaping first, then syntax.
// Supports: frontmatter (skipped), headings (with anchors), lists, quotes and callouts, code blocks, `code`,
// **bold**, *italics*, links [t](https://…), relative links and images (through MdOptions), GFM tables,
// Obsidian-style [[wikilinks]], HTML comments (dropped) and horizontal rules.

export interface MdOptions {
  /** Relative link target → href (e.g. "#docs/how-to/x"); null leaves plain text. */
  link?: (target: string) => string | null;
  /** Relative image path → URL inside the extension; null drops the image. */
  image?: (src: string) => string | null;
}

const esc = (s: string): string =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** Heading anchor; the same rule as tools/build_docs.py (lowercase, spaces → "-", other non-word characters dropped). */
export const slug = (s: string): string =>
  s.trim().toLowerCase().replace(/ /g, "-").replace(/[^\p{L}\p{N}_-]/gu, "");

function inline(src: string, o: MdOptions): string {
  const codes: string[] = [];
  let s = esc(src.replace(/\\\|/g, "|")).replace(/`([^`]+)`/g, (_m, c: string) => `\u0000${codes.push(c) - 1}\u0000`);
  s = s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (_m, alt: string, href: string) => {
    const url = /^https?:/.test(href) ? null : o.image?.(href) ?? null;  // remote images are never loaded
    return url ? `<img src="${esc(url)}" alt="${alt}" loading="lazy">` : `[${alt}]`;
  });
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t: string, href: string) => {
    if (/^https?:\/\//.test(href)) return `<a href="${href}" target="_blank" rel="noopener noreferrer">${t}</a>`;
    if (/^[a-z]+:/i.test(href) && !href.startsWith("akita:")) return t;
    const h = o.link?.(href.replace(/&amp;/g, "&"));
    return h ? `<a href="${esc(h)}">${t}</a>` : (o.link ? t : m);
  });
  s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*\w])\*([^*]+)\*/g, "$1<i>$2</i>");
  s = s.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_m, t: string, a?: string) => `<span class="wl" data-note="${t}">${a ?? t}</span>`);
  return s.replace(/\u0000(\d+)\u0000/g, (_m, i: string) => `<code>${esc(codes[Number(i)] ?? "")}</code>`);
}

const cells = (row: string): string[] => row.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim());
const isSep = (row: string): boolean => /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/.test(row);
const CALLOUT = /^\*\*(Note|Warning|Status|Tip|Important):\*\*\s*/i;

export function renderMarkdown(src: string, o: MdOptions = {}): string {
  let lines = String(src).replace(/\r\n/g, "\n").replace(/<!--[\s\S]*?-->/g, "").split("\n");
  if (lines[0] === "---") {
    const e = lines.indexOf("---", 1);
    if (e > 0) lines = lines.slice(e + 1);
  }
  const out: string[] = [];
  const stack: ("ul" | "ol")[] = [];
  let code: string | null = null;
  let lang = "";
  const close = (): void => { while (stack.length) out.push(`</${stack.pop()}>`); };
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i] ?? "";
    if (code !== null) {
      if (/^\s*```/.test(ln)) { out.push(`<pre data-lang="${esc(lang)}"><code>${esc(code)}</code></pre>`); code = null; } else code += ln.replace(/^ {3}/, "") + "\n";
      continue;
    }
    let m: RegExpMatchArray | null;
    if ((m = ln.match(/^\s*```(\w*)/))) { close(); code = ""; lang = m[1] ?? ""; continue; }
    if (ln.startsWith("|") && isSep(lines[i + 1] ?? "")) {
      close();
      const head = cells(ln);
      const body: string[][] = [];
      i += 2;
      while (i < lines.length && (lines[i] ?? "").startsWith("|")) body.push(cells(lines[i++] ?? ""));
      i--;
      out.push(`<div class="tblwrap"><table><thead><tr>${head.map((c) => `<th>${inline(c, o)}</th>`).join("")}</tr></thead><tbody>` +
        body.map((r) => `<tr>${head.map((_h, k) => `<td>${inline(r[k] ?? "", o)}</td>`).join("")}</tr>`).join("") + "</tbody></table></div>");
    } else if ((m = ln.match(/^(#{1,6})\s+(.*)/))) {
      close();
      const n = (m[1] ?? "#").length;
      const text = m[2] ?? "";
      out.push(`<h${n} id="${esc(slug(text.replace(/[`*]/g, "")))}">${inline(text, o)}</h${n}>`);
    } else if ((m = ln.match(/^(\s*)([-*]|\d+\.)\s+(.*)/))) {
      const kind = /\d/.test(m[2] ?? "") ? "ol" : "ul";
      const depth = Math.floor((m[1] ?? "").length / 2) + 1;
      while (stack.length > depth) out.push(`</${stack.pop()}>`);
      if (stack.length === depth && stack[depth - 1] !== kind) out.push(`</${stack.pop()}>`);
      while (stack.length < depth) { out.push(`<${kind}>`); stack.push(kind); }
      out.push(`<li>${inline(m[3] ?? "", o)}</li>`);
    } else if ((m = ln.match(/^>\s?(.*)/))) {
      close();
      const parts = [m[1] ?? ""];
      while (/^>/.test(lines[i + 1] ?? "")) parts.push((lines[++i] ?? "").replace(/^>\s?/, ""));
      const first = parts[0] ?? "";
      const c = first.match(CALLOUT);
      const body = parts.map((p, k) => inline(k === 0 && c ? p.replace(CALLOUT, "") : p, o)).join("<br>");
      out.push(c ? `<aside class="callout c-${c[1]?.toLowerCase()}"><b>${esc(c[1] ?? "")}</b> ${body}</aside>` : `<blockquote>${body}</blockquote>`);
    } else if (/^(-{3,}|\*{3,})$/.test(ln.trim())) { close(); out.push("<hr>"); }
    else if (!ln.trim()) close();
    else if (stack.length && /^\s{2,}\S/.test(ln)) out.push(`<p class="cont">${inline(ln.trim(), o)}</p>`);
    else {
      close();
      const para = [ln];
      while ((lines[i + 1] ?? "").trim() && !/^(#{1,6}\s|\s*```|\||>|\s*([-*]|\d+\.)\s)/.test(lines[i + 1] ?? "")) para.push(lines[++i] ?? "");
      out.push(`<p>${inline(para.join(" "), o)}</p>`);
    }
  }
  if (code !== null) out.push(`<pre><code>${esc(code)}</code></pre>`);
  close();
  return out.join("\n");
}

/** Safe insertion: parse in a separate document, then move the nodes (no innerHTML). */
export function renderInto(target: HTMLElement, src: string, o: MdOptions = {}): void {
  const doc = new DOMParser().parseFromString(renderMarkdown(src, o), "text/html");
  target.replaceChildren(...Array.from(doc.body.childNodes));
}
