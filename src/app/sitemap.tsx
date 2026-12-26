import type { MetadataRoute } from "next";
import { categories, getProducts } from "@/lib/catalog";
import { store } from "@/lib/config";
import { landingFor } from "@/lib/landing-pages";

// .tsx: نسخة Cloudflare تبني غير ملفات tsx (الـ API يخدم وحدو فـ worker)
export const dynamic = "force-static";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const products = await getProducts();
  return [
    { url: store.url, priority: 1 },
    ...categories.map((c) => ({ url: `${store.url}/category/${c.slug}`, priority: 0.8 })),
    ...products.map((p) => ({ url: `${store.url}${landingFor(p.slug, p.variants)?.href ?? `/products/${p.slug}`}`, priority: 0.9 })),
    { url: `${store.url}/policies/shipping` }, { url: `${store.url}/policies/returns` }, { url: `${store.url}/contact` },
  ];
}
