// بديل لـ next/headers
import { scope } from "./server";

export function readCookies(h: string | null) {
  const out = new Map<string, string>();
  for (const part of (h || "").split(/;\s*/)) {
    const i = part.indexOf("=");
    if (i < 1) continue;
    const v = part.slice(i + 1);
    try { out.set(part.slice(0, i), decodeURIComponent(v)); } catch { out.set(part.slice(0, i), v); }
  }
  return out;
}
export async function cookies() {
  const c = readCookies(scope.getStore()?.req.headers.get("cookie") ?? null);
  return { get: (name: string) => (c.has(name) ? { name, value: c.get(name)! } : undefined) };
}
export async function headers() { return scope.getStore()!.req.headers; }
