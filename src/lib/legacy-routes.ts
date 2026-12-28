import shopify from "@/data/shopify-redirects.json";
import { landingFor, oldPageFor } from "./landing-pages";

// روابط شوبيفاي القدام (الإعلانات، البوستات، جوجل) → الصفحة الصحيحة فالمتجر الجديد
// يستعملوها middleware (Vercel) وworker (Cloudflare). null = رابط عادي
export type Move = { path: string; status: 301 | 307 } | { path: string; rewrite: true } | null;

const OLD = new Map(Object.entries(shopify as Record<string, string>).map(([k, v]) => [k.normalize("NFC").toLowerCase(), v]));
const decode = (s: string) => { try { return decodeURIComponent(s); } catch { return s; } };
const oldProduct = (handle: string) => OLD.get(decode(handle).normalize("NFC").toLowerCase());

export function legacyMove(pathname: string): Move {
  const parts = pathname.split("/").filter(Boolean);
  // صفحة هبوط مطفية: نفس الرابط /lp/… (تاع الإعلانات) يورّي صفحة المنتج العادية، بلا تحويل، مع utm
  if (parts[0] === "lp") {
    const page = parts[1] ? oldPageFor(decode(parts[1])) : null;
    return page ? { path: page, rewrite: true } : null;
  }
  const to = (path: string, status: 301 | 307 = 301): Move => ({ path, status });
  // /products/<handle> و /collections/<x>/products/<handle>
  const pi = parts.indexOf("products");
  if (pi >= 0 && parts[pi + 1]) {
    const slug = oldProduct(parts[pi + 1]);
    // المنتج اللي عندو صفحة هبوط: الصفحة القديمة تتنحّى وتحوّل ليها (307 باش نقدرو نرجعوها)
    const lp = landingFor(slug ?? (pi === 0 ? decode(parts[1]).normalize("NFC") : ""));
    if (lp) return to(lp.href, 307);
    if (slug) return to(`/products/${slug}`);
    if (pi === 0) return null; // رابط جديد عادي
  }
  if (parts[0] === "collections") return to("/search");
  if (parts[0] === "pages") return to(parts[1]?.includes("contact") ? "/contact" : "/");
  if (parts[0] === "policies") {
    const page = /refund|return/.test(parts[1] || "") ? "/policies/returns" : /shipping/.test(parts[1] || "") ? "/policies/shipping" : "/";
    // الصفحة الجديدة نفسها: ما نحوّلوهاش لروحها (كانت تدور بلا نهاية وما تتحلش)
    return pathname === page ? null : to(page);
  }
  if (["cart", "account", "checkouts", "checkout"].includes(parts[0])) return to("/");
  return null;
}
