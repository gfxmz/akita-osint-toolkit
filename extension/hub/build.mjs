// Budowanie AKITA HUB: src/*.ts → build/*.js (esbuild, IIFE, bez eval), static/ → build/.
import { build, context } from "esbuild";
import { cpSync, mkdirSync, rmSync } from "node:fs";

const out = "build";
const watch = process.argv.includes("--watch");
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
cpSync("static", out, { recursive: true });
// Leaflet lokalnie (bez CDN): styl i grafiki kontrolek
cpSync("node_modules/leaflet/dist/leaflet.css", `${out}/vendor/leaflet/leaflet.css`);
cpSync("node_modules/leaflet/dist/images", `${out}/vendor/leaflet/images`, { recursive: true });

const opts = {
  entryPoints: { background: "src/background.ts", hub: "src/hub.ts" },
  outdir: out,
  bundle: true,
  format: "iife",
  target: ["firefox128"],
  charset: "utf8",
  legalComments: "none",
  sourcemap: false,
  minify: false,          // readable code makes reviewing the extension easier (AMO / audit)
  logLevel: "info",
};

if (watch) {
  const ctx = await context(opts);
  await ctx.watch();
  console.log("esbuild: watching for changes…");
} else {
  await build(opts);
}
