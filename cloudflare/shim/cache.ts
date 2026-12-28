// بديل لـ next/cache: الصفحات جاهزة من قبل، علاه كي يتبدّل منتج ولا إعداد نعاودو نبنيو الموقع (2–4 دقايق).
// DEPLOY_HOOK_URL = الرابط تاع «Deploy hook» فـ Cloudflare Pages. بلا بيه: التبديل يبان فالبناء الجاي.
import { dbSelect, dbUpsert } from "@/lib/db";
import { scope } from "./server";

const ROW = 3; // سطر فـ settings: وقتاش آخر بناء
const WINDOW = 30_000; // البناء يقرا المنتجات من بعد 30 ثانية على الأقل ← تبديلات متتابعة = بناء واحد

async function rebuild() {
  const hook = process.env.DEPLOY_HOOK_URL?.trim();
  if (!hook) { console.warn("rebuild: DEPLOY_HOOK_URL is not set"); return; }
  const [r] = await dbSelect<{ data: { rebuildAt?: number } }>("settings", { eq: { id: ROW }, limit: 1 }, { fresh: true }).catch(() => []);
  if (Date.now() - (r?.data?.rebuildAt || 0) < WINDOW) return;
  const res = await fetch(hook, { method: "POST" });
  if (!res.ok) { console.error("rebuild:", res.status); return; }
  await dbUpsert("settings", { id: ROW, data: { rebuildAt: Date.now() }, updated_at: new Date().toISOString() });
}

function ask() {
  const s = scope.getStore();
  if (!s || s.rebuild) return; // مرة وحدة فكل طلب
  s.rebuild = true;
  s.ctx.waitUntil(rebuild().catch((e) => console.error("rebuild:", String(e).slice(0, 200))));
}
export const revalidateTag = (tag: string) => { if (["catalog", "settings", "reviews"].includes(tag)) ask(); };
export const revalidatePath = ask as (path: string, type?: string) => void;
export const unstable_cache = <T>(f: T) => f;
