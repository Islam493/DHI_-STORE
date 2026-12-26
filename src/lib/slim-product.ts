import type { Product } from "./catalog";

// غير واش تحتاج الكارطة والبحث، باش الصفحة تبقى خفيفة
export const slimProduct = (p: Product): Product => ({
  id: p.id, slug: p.slug, name: p.name, tagline: p.tagline, category: p.category, active: p.active,
  price: p.price, compareAtPrice: p.compareAtPrice, variants: p.variants, images: p.images.slice(0, 1),
  description: p.description.slice(0, 6), featured: p.featured, stock: p.stock, freeShipping: p.freeShipping,
  ...(p.landing ? { landing: { headline: "", sub: p.landing.sub, problem: { title: "", points: [] }, benefits: p.landing.benefits.map((b) => ({ icon: "", title: b.title, text: "" })), uses: [], notes: [], faqs: [], specs: {} } } : {}),
});
