// Documentation tab test (DOCUMENTATION_PLAN.md §6.1): md.ts rendering and docs.ts routing/search in jsdom.
const fs = require("fs"); const path = require("path"); const assert = require("assert"); const { JSDOM } = require("jsdom");
const esbuild = require("esbuild");
const out = esbuild.buildSync({ stdin: { contents: 'export * from "./md"; export * from "./docs";', resolveDir: path.join(__dirname, "../src"), loader: "ts" },
  bundle: true, format: "cjs", platform: "neutral", write: false }).outputFiles[0].text;
const docsDir = path.join(__dirname, "../static/docs");
const dom = new JSDOM(`<!doctype html><body><section id="docs"><div class="doccrumb"></div><input class="docsearch"><div class="docresults"></div>
<nav class="doctree"></nav><article class="doccontent"></article><aside class="doctoc"></aside></section></body>`, { url: "moz-extension://akita/hub.html" });
const g = dom.window;
global.window = g; global.document = g.document; global.DOMParser = g.DOMParser; global.HTMLElement = g.HTMLElement; global.Node = g.Node;
global.location = g.location; global.history = g.history; global.navigator = g.navigator;
g.HTMLElement.prototype.scrollIntoView = function () {};
global.browser = { runtime: { getURL: (p) => "moz-extension://akita/" + p } };
global.fetch = async (u) => { const f = path.join(docsDir, decodeURIComponent(u.replace("moz-extension://akita/docs/", ""))); const t = fs.readFileSync(f, "utf8");
  return { text: async () => t, json: async () => JSON.parse(t) }; };
const mod = { exports: {} }; new Function("module", "exports", "require", out)(mod, mod.exports, require);
const { renderMarkdown, renderInto, slug, resolveLink, searchDocs, openDoc, setupDocs, helpButton } = mod.exports;

(async () => {
  // md.ts
  const h = renderMarkdown("# Title `x`\n\n| a | b |\n|---|---|\n| 1 \\| 2 | [p](../x.md#y) |\n\n> **Warning:** careful\n\n<!-- hidden -->\n![s](../img/a.png)\n[js](javascript:alert(1)) <script>x</script>",
    { link: (t) => "#docs/" + t, image: (s) => "u:" + s });
  assert.ok(h.includes('<h1 id="title-x">'), "heading anchor");
  assert.ok(h.includes("<table>") && h.includes("<td>1 | 2</td>"), "table with escaped pipe");
  assert.ok(h.includes('href="#docs/../x.md#y"'), "relative link through options");
  assert.ok(h.includes('class="callout c-warning"'), "callout");
  assert.ok(!h.includes("hidden"), "comments dropped");
  assert.ok(h.includes('<img src="u:../img/a.png"'), "image through options");
  assert.ok(!h.includes("javascript:") && !h.includes("<script>"), "no script injection");
  assert.strictEqual(slug("Purpose (Berkeley Protocol)"), "purpose-berkeley-protocol");
  const box = document.createElement("div"); renderInto(box, "## A\n\ntext"); assert.strictEqual(box.querySelector("h2").id, "a");
  // routing helpers
  assert.deepStrictEqual(resolveLink("process/plan", "../how-to/x.md#s"), { path: "how-to/x", anchor: "s" });
  assert.deepStrictEqual(resolveLink("reference/tools/dns", "../../process/recon.md"), { path: "process/recon", anchor: "" });
  // search
  const r = await searchDocs("triage");
  assert.ok(r.length && r[0].path === "process/triage", "search ranks the stage page first: " + (r[0] && r[0].path));
  // open a page
  const opened = []; setupDocs({ openTool: (id) => opened.push("tool:" + id), openStage: (s) => opened.push("stage:" + s), setHash: () => {} });
  await openDoc("process/triage#methodological-warnings");
  const c = document.querySelector(".doccontent");
  assert.ok(c.querySelector("h1").textContent.includes("Triage"), "page title");
  assert.ok(c.querySelector('a[href="#docs/process/plan"]'), "internal link rewritten");
  assert.ok(document.querySelectorAll(".doctree a").length > 50, "tree built from docs-toc.json");
  assert.ok(document.querySelector(".doctoc a"), "page headings");
  assert.ok(c.querySelector(".docfoot").textContent.includes("AKITA"), "footer with version");
  c.querySelector(".row button").click(); assert.deepStrictEqual(opened, ["stage:triage"], "Go to stage");
  await openDoc("reference/tools/dns"); c.querySelector(".row button").click(); assert.strictEqual(opened[1], "tool:dns", "Open tool");
  await openDoc("no/such/page"); assert.ok(c.textContent.includes("Page not found"));
  assert.strictEqual(helpButton("process/plan").textContent, "?");
  console.log("Docs: OK (" + r.length + " results for 'triage')");
})().catch((e) => { console.error(e); process.exit(1); });
