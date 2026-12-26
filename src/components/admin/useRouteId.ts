"use client";
import { usePathname } from "next/navigation";

// آخر جزء من الرابط (/admin/orders/<id>): الصفحة نفسها لكل الطلبيات، والمعلومات تجي من الـ API
export function useRouteId() {
  const last = usePathname().split("/").filter(Boolean).pop() || "";
  try { return decodeURIComponent(last); } catch { return last; }
}
