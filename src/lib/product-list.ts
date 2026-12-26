// ترتيب وبحث المنتجات: بلا قاعدة بيانات، علاه يخدمو فالسيرفر وفالمتصفح
import type { Product } from "./catalog";
import { landingFor } from "./landing-pages";

export const isOut = (p: Product) => typeof p.stock === "number" && p.stock <= 0;
export const isLow = (p: Product) => typeof p.stock === "number" && p.stock > 0 && p.stock <= (p.lowStock ?? 3);

export function discountPercent(p: { price: number; compareAtPrice: number | null }) {
  if (!p.compareAtPrice || p.compareAtPrice <= p.price) return 0;
  return Math.round((1 - p.price / p.compareAtPrice) * 100);
}

// بحث بالعربية (بلا تشكيل، أ/إ/آ = ا، ة = ه، ى = ي)
export function normalizeAr(s: string) {
  return s.toLowerCase().replace(/[ً-ٟـ]/g, "").replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").trim();
}

export function searchProducts(list: Product[], q: string) {
  const words = normalizeAr(q).split(/\s+/).filter(Boolean);
  if (!words.length) return list;
  return list.filter((p) => {
    const hay = normalizeAr([p.name, p.tagline, p.landing?.sub || "", ...(p.landing?.benefits.map((b) => b.title) || []), ...p.description.slice(0, 6)].join(" "));
    return words.every((w) => hay.includes(w));
  });
}

export type SortKey = "featured" | "price-asc" | "price-desc" | "discount";
export function sortProducts(list: Product[], sort: SortKey) {
  const l = [...list];
  // السعر اللي يبان فالكارطة (صفحة الهبوط إذا كاينة)
  const shown = (p: Product) => { const lp = landingFor(p.slug, p.variants); return lp ? { price: lp.price, compareAtPrice: lp.compareAt } : p; };
  if (sort === "price-asc") l.sort((a, b) => shown(a).price - shown(b).price);
  if (sort === "price-desc") l.sort((a, b) => shown(b).price - shown(a).price);
  if (sort === "discount") l.sort((a, b) => discountPercent(shown(b)) - discountPercent(shown(a)));
  if (sort === "featured") l.sort((a, b) => Number(!!b.featured) - Number(!!a.featured));
  return l;
}
