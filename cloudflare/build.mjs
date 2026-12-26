// بناء المتجر لـ Cloudflare Pages:  npm run build:cf  ← الناتج فـ out/
// Build command: npm run build:cf   |   Build output directory: out
import { build } from "esbuild";
import sharp from "sharp";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { copyFile, mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { pathToFileURL } from "node:url";

const ROOT = join(import.meta.dirname, "..");
const OUT = join(ROOT, "out");
const TMP = join(ROOT, "node_modules/.cache/dhi-cf"); // ماشي فـ .next: البناء يفرّغو
const SUPABASE_URL = (process.env.SUPABASE_URL || "https://yzdthmojhvcjgqmejnyu.supabase.co").trim().replace(/\/+$/, "");
const die = (m) => { console.error(`\n❌ ${m}\n`); process.exit(1); };
const walk = async (d) => (await readdir(d, { withFileTypes: true, recursive: true })).filter((f) => f.isFile()).map((f) => join(f.parentPath, f.name));

// 1) المفاتيح: ما نبنيوش بأسعار قديمة إذا قاعدة البيانات ما جاوبتش
const need = ["SUPABASE_SERVICE_ROLE_KEY", "ADMIN_PASSWORD", "ECOTRACK_TOKEN"].filter((k) => !process.env[k]?.trim());
if (need.includes("SUPABASE_SERVICE_ROLE_KEY")) die(`مفتاح ناقص فـ Environment variables / missing: ${need.join(", ")}`);
if (need.length) console.warn(`⚠️ missing: ${need.join(", ")}`);
const key = process.env.SUPABASE_SERVICE_ROLE_KEY.trim();
for (const t of ["products", "settings"]) {
  const r = await fetch(`${SUPABASE_URL}/rest/v1/${t}?select=id&limit=1`, { headers: { apikey: key, ...(key.startsWith("sb_") ? {} : { Authorization: `Bearer ${key}` }) } }).catch((e) => die(`Supabase: ${e.cause?.code || e.message}`));
  if (!r.ok) die(`Supabase رفض المفتاح (${t}: ${r.status}). شوف SUPABASE_SERVICE_ROLE_KEY`);
  if (!(await r.json()).length) die(`Supabase: ${t} فارغة ولا المفتاح ماشي service_role`);
}

// 2) الصور: WebP بكل المقاسات
const WIDTHS = [96, 192, 384, 640, 828, 1080];
const pub = join(ROOT, "public");
const pics = (await walk(pub)).filter((f) => /\.(png|jpe?g|webp)$/i.test(f) && !relative(pub, f).startsWith("app/")).sort();
await rm(TMP, { recursive: true, force: true });
await mkdir(join(TMP, "img"), { recursive: true });
const manifest = {};
const queue = [...pics];
await Promise.all(Array.from({ length: 4 }, async () => {
  for (let f; (f = queue.shift()); ) {
    const buf = await readFile(f);
    const hash = createHash("sha256").update(buf).digest("hex").slice(0, 10);
    const { width: full } = await sharp(buf).metadata();
    const widths = [...new Set(WIDTHS.map((w) => Math.min(w, full)))];
    await Promise.all(widths.map((w) => sharp(buf).resize({ width: w }).webp({ quality: 80 }).toFile(join(TMP, "img", `${hash}-${w}.webp`))));
    manifest["/" + relative(pub, f)] = [hash, widths];
  }
}));
console.log(`🖼️ ${pics.length} images`);

// 3) الصفحات (Next export)
await rm(OUT, { recursive: true, force: true });
const next = spawnSync(process.execPath, [join(ROOT, "node_modules/next/dist/bin/next"), "build"], {
  cwd: ROOT, stdio: "inherit",
  env: { ...process.env, SUPABASE_URL, DHI_HOST: "cloudflare", CF_PAGES: "1", DHI_IMAGES: JSON.stringify(manifest) },
});
if (next.status) die("next build");
await mkdir(join(OUT, "_img"));
for (const f of await readdir(join(TMP, "img"))) await copyFile(join(TMP, "img", f), join(OUT, "_img", f));

// 4) الـ API وروابط شوبيفاي ← out/_worker.js
const api = join(ROOT, "src/app/api");
const routes = (await walk(api)).filter((f) => f.endsWith("/route.ts")).map((f) => relative(join(ROOT, "src/app"), f).replace(/\/route\.ts$/, ""))
  .sort((a, b) => Number(a.includes("[")) - Number(b.includes("[")) || a.localeCompare(b));
const table = `export default [\n${routes.map((r) => `[/^\\/${r.replace(/\[(\w+)\]/g, "(?<$1>[^/]+)").replace(/\//g, "\\/")}$/, () => import(${JSON.stringify(join(ROOT, "src/app", r, "route.ts"))})]`).join(",\n")}\n];`;
const shim = (n) => join(ROOT, "cloudflare/shim", n);
const common = { bundle: true, format: "esm", target: "es2022", absWorkingDir: ROOT, tsconfig: join(ROOT, "tsconfig.json"), logLevel: "warning" };
await build({
  ...common, entryPoints: [join(ROOT, "cloudflare/worker.ts")], outfile: join(OUT, "_worker.js"), minify: true, keepNames: false,
  conditions: ["workerd", "worker", "browser"], mainFields: ["module", "main"], external: ["node:*", "cloudflare:*"],
  alias: { "next/server": shim("server.ts"), "next/headers": shim("headers.ts"), "next/cache": shim("cache.ts"), "web-push": shim("web-push.ts"), crypto: "node:crypto", fs: "node:fs", path: "node:path" },
  define: { "process.env.NODE_ENV": '"production"', "process.env.CF_PAGES": '"1"', "process.env.SUPABASE_URL": JSON.stringify(SUPABASE_URL) },
  plugins: [{ name: "routes", setup(b) {
    b.onResolve({ filter: /^virtual:routes$/ }, () => ({ path: "routes", namespace: "v" }));
    b.onLoad({ filter: /.*/, namespace: "v" }, () => ({ contents: table, loader: "js", resolveDir: ROOT }));
  } }],
});

// 5) الصفحات اللي تتبدّل وجهتها: نستعملو نفس القاعدة تاع middleware
await build({ ...common, entryPoints: [join(ROOT, "src/lib/legacy-routes.ts")], outfile: join(TMP, "legacy.mjs"), platform: "node" });
const { legacyMove } = await import(pathToFileURL(join(TMP, "legacy.mjs")).href);
const html = (await walk(OUT)).map((f) => "/" + relative(OUT, f)).filter((f) => f.endsWith(".html"));
const pages = html.map((f) => f.slice(0, -5));
for (const p of pages.filter((p) => p.startsWith("/lp/"))) {
  const m = legacyMove(p); // صفحة هبوط مطفية: نفس الرابط يورّي صفحة المنتج
  if (m?.rewrite) for (const x of [".html", ".txt"]) if (existsSync(join(OUT, m.path + x))) await copyFile(join(OUT, m.path + x), join(OUT, p + x));
}
const direct = pages.filter((p) => /^\/(products|policies)\//.test(p) && !legacyMove(p));
const include = ["/api/*", "/admin/*", "/products/*", "/collections/*", "/pages/*", "/policies/*", "/cart/*", "/account/*", "/checkouts/*", "/checkout"];
const imgs = pics.map((f) => "/" + relative(pub, f)).filter((f) => /^\/products\/[^/]+$/.test(f));
// الأهم أولاً (الحد 100 قاعدة): الصفحات، ومن بعد ملفات التنقل، ومن بعد الصور
const exclude = [...direct, ...direct.map((p) => p + ".txt"), ...imgs].filter((r) => r.length <= 100).slice(0, 98 - include.length);
await writeFile(join(OUT, "_routes.json"), JSON.stringify({ version: 1, include, exclude }, null, 1));

// 6) الكاش
await writeFile(join(OUT, "_headers"), `/_next/static/*
  Cache-Control: public, max-age=31536000, immutable
/_img/*
  Cache-Control: public, max-age=31536000, immutable
/ads/*
  Cache-Control: public, max-age=86400
/guides/*
  Cache-Control: public, max-age=86400
/*
  X-Content-Type-Options: nosniff
https://:project.pages.dev/*
  X-Robots-Tag: noindex
`);

const files = await walk(OUT);
if (files.length > 19000) die(`too many files: ${files.length}`);
console.log(`\n✅ Cloudflare: ${pages.length} pages, ${routes.length} API routes, ${files.length} files`);
