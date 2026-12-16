// صفحات الهبوط تاع الإعلانات اللي عندهم سعر خاص بيهم (غير فالصفحة هاذي، صفحة المنتج العادية تبقى بسعر اللوحة).
// السعر يتحسب فالسيرفر من هنا، ماشي من المتصفح ← حتى واحد ما يقدر يبدّلو.
const pages: Record<string, { product: string; price: number }> = {
  "bulb-camera-360": { product: "bulb-camera-360", price: 5900 },
};

// السعر الخاص إذا الطلبية جات من صفحة هبوط تاع نفس المنتج (المنتجات اللي فيهم أنواع ما يتبدّلوش)
export function landingPrice(lp: unknown, p: { slug: string; variants: unknown[] }): number | null {
  if (typeof lp !== "string" || !Object.hasOwn(pages, lp)) return null;
  const page = pages[lp];
  return page.product === p.slug && !p.variants.length ? page.price : null;
}

// كارطة المنتج فالمتجر (الأقسام، الرئيسية، البحث، «منتجات أخرى») تودّي لصفحة الهبوط وتبيّن سعرها، باش الزبون يشوف سعر واحد.
// صفحة المنتج العادية (/products/…) تبقى بسعر اللوحة للروابط القدام.
export function landingFor(slug: string, variants: unknown[] = []): { href: string; price: number } | null {
  if (variants.length) return null;
  for (const [id, page] of Object.entries(pages)) if (page.product === slug) return { href: `/lp/${id}`, price: page.price };
  return null;
}
