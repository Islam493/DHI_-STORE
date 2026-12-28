// بديل خفيف لـ next/server فـ Cloudflare: نفس ملفات الـ API تاع المتجر تخدم بلا Next
import { AsyncLocalStorage } from "node:async_hooks";

export type Ctx = { waitUntil(p: Promise<unknown>): void };
export const scope = new AsyncLocalStorage<{ ctx: Ctx; req: Request; rebuild?: boolean }>();

type CookieOpts = { path?: string; maxAge?: number; httpOnly?: boolean; secure?: boolean; sameSite?: string };

export class NextResponse extends Response {
  get cookies() {
    const h = this.headers;
    return {
      set(name: string, value: string, o: CookieOpts = {}) {
        h.append("Set-Cookie", [
          `${name}=${encodeURIComponent(value)}`, `Path=${o.path || "/"}`,
          o.maxAge !== undefined ? `Max-Age=${o.maxAge}` : "", o.httpOnly ? "HttpOnly" : "",
          o.secure ? "Secure" : "", o.sameSite ? `SameSite=${o.sameSite}` : "",
        ].filter(Boolean).join("; "));
      },
    };
  }
  static json(data: unknown, init?: ResponseInit) {
    const h = new Headers(init?.headers);
    if (!h.has("content-type")) h.set("content-type", "application/json; charset=utf-8");
    return new NextResponse(JSON.stringify(data), { ...init, headers: h });
  }
  static redirect(url: string | URL, init: number | ResponseInit = 307) {
    const status = typeof init === "number" ? init : init.status || 307;
    return new NextResponse(null, { status, headers: { Location: String(url) } });
  }
}
export type NextRequest = Request;

// خدمة من بعد الجواب (تنبيهات، بيكسل…): الزبون ما يستناش
export function after(task: (() => unknown) | Promise<unknown>) {
  const p = Promise.resolve().then(() => (typeof task === "function" ? task() : task)).catch((e) => console.error("after:", String(e).slice(0, 200)));
  scope.getStore()?.ctx.waitUntil(p);
}
