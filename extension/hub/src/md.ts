// Minimalny, bezpieczny renderer Markdown: najpierw escapowanie HTML, potem składnia.
// Obsługuje: frontmatter (pomijany), nagłówki, listy, cytaty, bloki kodu, `kod`, **pogrubienie**, *kursywę*,
// linki [t](https://…) i [[wikilinki]] w stylu Obsidian, linie poziome.

const esc = (s: string): string =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function inline(src: string): string {
  let s = esc(src);
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/(^|[^*])\*([^*]+)\*/g, "$1<i>$2</i>");
  s = s.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_m, t: string, a?: string) => `<span class="wl" data-note="${t}">${a ?? t}</span>`);
  s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  return s;
}

export function renderMarkdown(src: string): string {
  let lines = String(src).replace(/\r\n/g, "\n").split("\n");
  if (lines[0] === "---") {
    const e = lines.indexOf("---", 1);
    if (e > 0) lines = lines.slice(e + 1);
  }
  const out: string[] = [];
  let list: "ul" | "ol" | null = null;
  let code: string | null = null;
  const close = (): void => {
    if (list) { out.push(`</${list}>`); list = null; }
  };
  for (const ln of lines) {
    if (code !== null) {
      if (/^```/.test(ln)) { out.push(`<pre><code>${esc(code)}</code></pre>`); code = null; } else code += ln + "\n";
      continue;
    }
    if (/^```/.test(ln)) { close(); code = ""; continue; }
    let m: RegExpMatchArray | null;
    if ((m = ln.match(/^(#{1,6})\s+(.*)/))) {
      close();
      const n = (m[1] ?? "#").length;
      out.push(`<h${n}>${inline(m[2] ?? "")}</h${n}>`);
    } else if ((m = ln.match(/^\s*[-*]\s+(.*)/))) {
      if (list !== "ul") { close(); out.push("<ul>"); list = "ul"; }
      out.push(`<li>${inline(m[1] ?? "")}</li>`);
    } else if ((m = ln.match(/^\s*\d+\.\s+(.*)/))) {
      if (list !== "ol") { close(); out.push("<ol>"); list = "ol"; }
      out.push(`<li>${inline(m[1] ?? "")}</li>`);
    } else if ((m = ln.match(/^>\s?(.*)/))) {
      close();
      out.push(`<blockquote>${inline(m[1] ?? "")}</blockquote>`);
    } else if (/^(-{3,}|\*{3,})$/.test(ln.trim())) { close(); out.push("<hr>"); }
    else if (!ln.trim()) close();
    else { close(); out.push(`<p>${inline(ln)}</p>`); }
  }
  if (code !== null) out.push(`<pre><code>${esc(code)}</code></pre>`);
  close();
  return out.join("\n");
}

/** Bezpieczne wstawienie: parsowanie w osobnym dokumencie, przeniesienie węzłów (bez innerHTML). */
export function renderInto(target: HTMLElement, src: string): void {
  const doc = new DOMParser().parseFromString(renderMarkdown(src), "text/html");
  target.replaceChildren(...Array.from(doc.body.childNodes));
}
