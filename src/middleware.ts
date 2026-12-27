import { NextResponse, type NextRequest } from "next/server";
import { ADMIN_COOKIE, readSession } from "@/lib/auth";
import shopify from "@/data/shopify-redirects.json";
import { landingFor, oldPageFor } from "@/lib/landing-pages";

// روابط شوبيفاي القدام (الإعلانات، البوستات، جوجل) → الصفحة الصحيحة فالمتجر الجديد
const OLD = new Map(Object.entries(shopify as Record<string, string>).map(([k, v]) => [k.normalize("NFC").toLowerCase(), v]));
const decode = (s: string) => { try { return decodeURIComponent(s); } catch { return s; } };
const oldProduct = (handle: string) => OLD.get(decode(handle).normalize("NFC").toLowerCase());

function legacy(req: NextRequest) {
  const parts = req.nextUrl.pathname.split("/").filter(Boolean);
  // صفحة هبوط مطفية: نفس الرابط /lp/… (تاع الإعلانات) يورّي صفحة المنتج العادية، بلا تحويل، مع utm
  if (parts[0] === "lp") {
    const page = parts[1] ? oldPageFor(decode(parts[1])) : null;
    if (!page) return NextResponse.next();
    const url = req.nextUrl.clone();
    url.pathname = page;
    return NextResponse.rewrite(url);
  }
  const to = (path: string, status = 301) => {
    const url = req.nextUrl.clone();
    url.pathname = path;
    url.search = req.nextUrl.search; // نخليو utm_… تاع الإعلانات
    return NextResponse.redirect(url, status);
  };
  // /products/<handle> و /collections/<x>/products/<handle>
  const pi = parts.indexOf("products");
  if (pi >= 0 && parts[pi + 1]) {
    const slug = oldProduct(parts[pi + 1]);
    // المنتج اللي عندو صفحة هبوط: الصفحة القديمة تتنحّى وتحوّل ليها (307 باش نقدرو نرجعوها)
    const lp = landingFor(slug ?? (pi === 0 ? decode(parts[1]).normalize("NFC") : ""));
    if (lp) return to(lp.href, 307);
    if (slug) return to(`/products/${slug}`);
    if (pi === 0) return NextResponse.next(); // رابط جديد عادي
  }
  if (parts[0] === "collections") return to("/search");
  if (parts[0] === "pages") return to(parts[1]?.includes("contact") ? "/contact" : "/");
  if (parts[0] === "policies") {
    const page = /refund|return/.test(parts[1] || "") ? "/policies/returns" : /shipping/.test(parts[1] || "") ? "/policies/shipping" : "/";
    // الصفحة الجديدة نفسها: ما نحوّلوهاش لروحها (كانت تدور بلا نهاية وما تتحلش)
    return req.nextUrl.pathname === page ? NextResponse.next() : to(page);
  }
  if (["cart", "account", "checkouts", "checkout"].includes(parts[0])) return to("/");
  return NextResponse.next();
}

export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;
  if (!pathname.startsWith("/admin") && !pathname.startsWith("/api/admin")) return legacy(req);
  if (pathname === "/admin/login" || pathname === "/api/admin/login") return NextResponse.next();
  if (await readSession(req.cookies.get(ADMIN_COOKIE)?.value)) return NextResponse.next();
  if (pathname.startsWith("/api/")) return NextResponse.json({ error: "لازم تدخل" }, { status: 401 });
  const url = req.nextUrl.clone();
  url.pathname = "/admin/login";
  url.search = "";
  return NextResponse.redirect(url);
}

export const config = {
  matcher: ["/admin/:path*", "/api/admin/:path*", "/lp/:path*", "/products/:path*", "/collections/:path*", "/pages/:path*", "/policies/:path*", "/cart", "/cart/:path*", "/account/:path*", "/checkouts/:path*", "/checkout"],
};
