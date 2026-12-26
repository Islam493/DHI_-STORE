import { NextResponse, type NextRequest } from "next/server";
import { ADMIN_COOKIE, readSession } from "@/lib/auth";
import { legacyMove } from "@/lib/legacy-routes";

function legacy(req: NextRequest) {
  const m = legacyMove(req.nextUrl.pathname);
  if (!m) return NextResponse.next();
  const url = req.nextUrl.clone(); // نخليو utm_… تاع الإعلانات
  url.pathname = m.path;
  return "rewrite" in m ? NextResponse.rewrite(url) : NextResponse.redirect(url, m.status);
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
