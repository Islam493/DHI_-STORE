// المتجر على Cloudflare Pages (الخطة المجانية): الصفحات ملفات جاهزة (باطل وبلا حد)،
// وهاذ الملف يخدم غير الـ API، دخول اللوحة، وروابط شوبيفاي القدام (شوف _routes.json).
import { env as host } from "cloudflare:workers";
import routes from "virtual:routes";
import { ADMIN_COOKIE, readSession } from "@/lib/auth";
import { legacyMove } from "@/lib/legacy-routes";
import { readCookies } from "./shim/headers";
import { NextResponse, scope, type Ctx } from "./shim/server";

type Env = { ASSETS: { fetch(r: Request): Promise<Response> } } & Record<string, unknown>;
type Handler = (req: Request, ctx: { params: Promise<Record<string, string>> }) => Promise<Response> | Response;

const dec = (s: string) => { try { return decodeURIComponent(s); } catch { return s; } };

async function api(req: Request, pathname: string, ctx: Ctx): Promise<Response> {
  for (const [re, load] of routes) {
    const m = pathname.match(re);
    if (!m) continue;
    const mod = await load();
    const h = mod[req.method] as Handler | undefined;
    if (!h) return NextResponse.json({ error: "method" }, { status: 405 });
    const params = Object.fromEntries(Object.entries(m.groups || {}).map(([k, v]) => [k, dec(v)]));
    return scope.run({ ctx, req }, () => h(req, { params: Promise.resolve(params) }));
  }
  return NextResponse.json({ error: "not found" }, { status: 404 });
}

const setEnv = (e: Record<string, unknown>) => { for (const [k, v] of Object.entries(e)) if (typeof v === "string" && process.env[k] !== v) process.env[k] = v; };

// الـ API اللي يستعملهم الزبون واللوحة ديما: نحمّلوهم قبل أول طلب (وقت التشغيل ما يتحسبش من 10ms تاع الخطة المجانية).
// المفاتيح لازم تكون واجدة قبل، خاطر الملفات تقراهم كي تتحمّل
setEnv(host);
if (process.env.SUPABASE_SERVICE_ROLE_KEY) {
  const hot = ["orders", "abandoned", "communes", "admin/login", "admin/me", "admin/notify", "admin/orders", "admin/stats"].map((p) => `/api/${p}`);
  for (const p of hot) await routes.find(([re]) => re.test(p))?.[1]();
}

const worker = {
  async fetch(req: Request, env: Env, ctx: Ctx): Promise<Response> {
    setEnv(env);
    const url = new URL(req.url);
    const { pathname } = url;
    const asset = (path: string) => { const u = new URL(url); u.pathname = path; return env.ASSETS.fetch(new Request(u, req)); };
    try {
      const isApi = pathname.startsWith("/api/");
      if (pathname.startsWith("/api/admin/") || pathname === "/admin" || pathname.startsWith("/admin/")) {
        const open = /^\/(api\/)?admin\/login(\.txt)?$/.test(pathname);
        if (!open && !(await readSession(readCookies(req.headers.get("cookie")).get(ADMIN_COOKIE)))) {
          return isApi ? NextResponse.json({ error: "لازم تدخل" }, { status: 401 }) : NextResponse.redirect(new URL("/admin/login", url));
        }
        // صفحة طلبية/منتج/زبون: ملف واحد جاهز لكل الأرقام
        const d = pathname.match(/^\/admin\/(orders|products|customers)\/([^/]+?)(\.txt)?$/);
        if (d) return await asset(`/admin/${d[1]}/${d[1] === "products" && d[2] === "new" ? "new" : "_"}${d[3] || ""}`);
      }
      if (isApi) {
        // IP الزبون الحقيقي (Cloudflare يعطيه فـ CF-Connecting-IP)
        const h = new Headers(req.headers);
        h.set("x-forwarded-for", req.headers.get("cf-connecting-ip") || "");
        return await api(new Request(req, { headers: h }), pathname, ctx);
      }
      const move = legacyMove(pathname);
      if (move && "rewrite" in move) return await asset(move.path);
      if (move) { url.pathname = move.path; return NextResponse.redirect(url, move.status); }
      return await env.ASSETS.fetch(req);
    } catch (e) {
      console.error(pathname, e);
      return NextResponse.json({ error: "صرا مشكل، عاود جرّب" }, { status: 500 });
    }
  },
};
export default worker;
