// PageLab: analiza otwartej strony wykonywana w karcie (scripting.executeScript).
// Funkcja collectPage musi być samowystarczalna — jest serializowana i uruchamiana w kontekście strony.

export interface PageReport {
  url: string; title: string; when: string; lang: string;
  meta: [string, string][];
  ids: [string, string, string][];          // [rodzaj, identyfikator, gdzie szukać powiązań]
  trackers: [string, string][];             // [usługa, adres skryptu]
  social: [string, string][];               // [serwis, adres]
  contacts: [string, string][];             // [rodzaj, wartość]
  external: [string, number][];             // [domena, liczba linków]
  links: [string, string, string][];        // [adres, tekst, wewnętrzny/zewnętrzny]
  scripts: string[];
  forms: [string, string, string][];        // [akcja, metoda, pola]
  iframes: string[];
  jsonld: string[];
  counts: Record<string, number>;
}

export function collectPage(): PageReport {
  const uniq = <T,>(a: T[]): T[] => [...new Set(a)];
  const host = location.hostname.replace(/^www\./, "");
  const abs = (h: string): string => { try { return new URL(h, location.href).href; } catch { return ""; } };
  const meta: [string, string][] = [];
  document.querySelectorAll("meta[name],meta[property],meta[http-equiv]").forEach((m) => {
    const k = m.getAttribute("name") ?? m.getAttribute("property") ?? m.getAttribute("http-equiv") ?? "";
    const v = m.getAttribute("content") ?? "";
    if (k && v && !/^(viewport|theme-color|format-detection|msapplication)/i.test(k)) meta.push([k, v.slice(0, 400)]);
  });
  const canon = document.querySelector<HTMLLinkElement>("link[rel=canonical]")?.href;
  if (canon) meta.push(["canonical", canon]);
  const html = document.documentElement.outerHTML.slice(0, 3_000_000);
  const text = (document.body?.innerText ?? document.body?.textContent ?? "").slice(0, 1_000_000);
  const ids: [string, string, string][] = [];
  const addIds = (rx: RegExp, kind: string, pivot: (id: string) => string): void => {
    for (const m of uniq([...html.matchAll(rx)].map((x) => x[1] ?? x[0]))) ids.push([kind, m, pivot(m)]);
  };
  addIds(/\b(UA-\d{4,10}-\d{1,4})\b/g, "Google Analytics (UA)", (i) => `https://builtwith.com/relationships/tag/${i.replace(/-\d+$/, "")}`);
  addIds(/\b(G-[A-Z0-9]{6,12})\b/g, "Google Analytics 4", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  addIds(/\b(GTM-[A-Z0-9]{4,9})\b/g, "Google Tag Manager", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  addIds(/\b(ca-pub-\d{10,20})\b/g, "Google AdSense", (i) => `https://builtwith.com/relationships/tag/${i}`);
  addIds(/fbq\(\s*['"]init['"]\s*,\s*['"](\d{10,20})['"]/g, "Meta Pixel", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  addIds(/(?:ym\(|mc\.yandex\.ru\/watch\/)(\d{6,10})/g, "Yandex Metrika", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  addIds(/\b(pub-\d{10,20})\b/g, "Google AdSense (pub)", (i) => `https://builtwith.com/relationships/tag/ca-${i}`);
  addIds(/google-site-verification["'\s]+content=["']([\w-]{20,60})/g, "weryfikacja Google", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  addIds(/yandex-verification["'\s]+content=["']([\w-]{8,40})/g, "weryfikacja Yandex", (i) => `https://publicwww.com/websites/%22${i}%22/`);
  const scripts = uniq([...document.scripts].map((s) => s.src).filter(Boolean));
  const TR: [RegExp, string][] = [[/google-analytics\.com|googletagmanager\.com\/gtag/, "Google Analytics"], [/googletagmanager\.com\/gtm/, "Google Tag Manager"],
    [/connect\.facebook\.net/, "Meta Pixel"], [/mc\.yandex\.ru/, "Yandex Metrika"], [/hotjar\.com/, "Hotjar"], [/clarity\.ms/, "Microsoft Clarity"],
    [/doubleclick\.net|googlesyndication/, "Google Ads"], [/gemius/, "Gemius"], [/analytics\.tiktok\.com/, "TikTok Pixel"], [/top-fwz1\.mail\.ru|vk\.com\/js/, "VK / Mail.ru"],
    [/snap\.licdn\.com/, "LinkedIn Insight"], [/cdn\.cookielaw|cookiebot|didomi/, "zgody cookies (CMP)"], [/matomo|piwik/, "Matomo"], [/cloudflareinsights/, "Cloudflare Analytics"]];
  const trackers: [string, string][] = [];
  for (const s of scripts) for (const [rx, n] of TR) if (rx.test(s)) trackers.push([n, s]);
  const as = [...document.querySelectorAll<HTMLAnchorElement>("a[href]")];
  const links: [string, string, string][] = [];
  const ext: Record<string, number> = {};
  const SOC: [RegExp, string][] = [[/facebook\.com\/(?!sharer|share|dialog|plugins|tr\b)[\w.-]+/i, "Facebook"], [/(?:twitter|x)\.com\/(?!intent|share|home)\w+/i, "X/Twitter"],
    [/instagram\.com\/[\w.]+/i, "Instagram"], [/t\.me\/[\w+]+/i, "Telegram"], [/vk\.com\/[\w.]+/i, "VK"], [/tiktok\.com\/@[\w.]+/i, "TikTok"],
    [/youtube\.com\/(?:@|channel\/|c\/|user\/)[\w-]+/i, "YouTube"], [/linkedin\.com\/(?:in|company)\/[\w-]+/i, "LinkedIn"], [/ok\.ru\/[\w.]+/i, "OK.ru"],
    [/github\.com\/[\w-]+/i, "GitHub"], [/rumble\.com\/c\/[\w-]+/i, "Rumble"], [/odysee\.com\/@[\w-]+/i, "Odysee"], [/patreon\.com\/[\w-]+/i, "Patreon"]];
  const social: [string, string][] = [];
  const contacts: [string, string][] = [];
  for (const a of as) {
    const h = abs(a.getAttribute("href") ?? "");
    if (h.startsWith("mailto:")) { contacts.push(["e-mail (link)", decodeURIComponent(h.slice(7).split("?")[0] ?? "")]); continue; }
    if (h.startsWith("tel:")) { contacts.push(["telefon (link)", h.slice(4)]); continue; }
    if (!/^https?:/.test(h)) continue;
    let d = "";
    try { d = new URL(h).hostname.replace(/^www\./, ""); } catch { continue; }
    const internal = d === host || d.endsWith("." + host);
    if (!internal) ext[d] = (ext[d] ?? 0) + 1;
    links.push([h, (a.innerText || a.title || "").trim().replace(/\s+/g, " ").slice(0, 120), internal ? "wewnętrzny" : "zewnętrzny"]);
    for (const [rx, n] of SOC) { const m = rx.exec(h); if (m) social.push([n, "https://" + m[0].replace(/^https?:\/\//, "")]); }
  }
  for (const e of uniq(text.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/gi) ?? [])) contacts.push(["e-mail (tekst)", e]);
  for (const p of uniq(text.match(/(?:\+48[\s-]?)?(?<!\d)\d{3}[\s-]\d{3}[\s-]\d{3}(?!\d)|\+\d{1,3}[\s-]?\(?\d{2,4}\)?[\s-]?\d{3}[\s-]?\d{2,4}[\s-]?\d{0,4}/g) ?? [])) contacts.push(["telefon (tekst)", p.trim()]);
  for (const n of uniq(text.match(/NIP[:\s]*\d{3}-?\d{3}-?\d{2}-?\d{2}|KRS[:\s]*\d{10}|REGON[:\s]*\d{9,14}/gi) ?? [])) contacts.push(["identyfikator firmy", n]);
  const forms: [string, string, string][] = [...document.forms].map((f) => [abs(f.getAttribute("action") ?? location.href), (f.method || "get").toUpperCase(),
    [...f.elements].map((e) => (e as HTMLInputElement).type === "password" ? "HASŁO" : ((e as HTMLInputElement).name || (e as HTMLInputElement).type || "")).filter(Boolean).slice(0, 12).join(", ")]);
  const iframes = uniq([...document.querySelectorAll("iframe")].map((f) => f.src).filter(Boolean));
  const jsonld = [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => (s.textContent ?? "").trim().slice(0, 2000));
  return {
    url: location.href, title: document.title, when: new Date().toISOString(), lang: document.documentElement.lang,
    meta, ids, trackers: uniq(trackers.map((t) => t.join("\u0001"))).map((t) => t.split("\u0001") as [string, string]),
    social: uniq(social.map((s) => s.join("\u0001"))).map((s) => s.split("\u0001") as [string, string]),
    contacts: uniq(contacts.map((s) => s.join("\u0001"))).map((s) => s.split("\u0001") as [string, string]),
    external: Object.entries(ext).sort((a, b) => b[1] - a[1]), links: links.slice(0, 2000), scripts, forms, iframes, jsonld,
    counts: { linków: links.length, zewnętrznych: links.filter((l) => l[2] === "zewnętrzny").length, obrazów: document.images.length, skryptów: document.scripts.length, formularzy: forms.length, ramek: iframes.length },
  };
}
