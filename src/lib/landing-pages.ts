// صفحات الهبوط تاع الإعلانات اللي عندهم سعر خاص بيهم (غير فالصفحة هاذي، صفحة المنتج العادية تبقى بسعر اللوحة).
// السعر يتحسب فالسيرفر من هنا، ماشي من المتصفح ← حتى واحد ما يقدر يبدّلو.
// compareAt = سعر مشطوب للصفحة (اختياري). بلا بيه: سعر واحد برك، ما ناخدوش السعر المشطوب تاع اللوحة
// (كان 5,900 فاللوحة ← كان يبان «وفّر 100 دج» و«-2%»، تخفيض صغير يبان مزيّف).
// off: صفحة الهبوط مطفية ← الرابط /lp/… يورّي صفحة المنتج العادية (rewrite فـ middleware، الرابط ما يتبدّلش)،
// والكارطات والـ sitemap يرجعو لـ /products/…. للرجوع لصفحة الهبوط: نحّي off.
const pages: Record<string, { product: string; price: number; compareAt?: number; off?: boolean }> = {
  // 20 ديسمبر: «صفحة منتج رجع القديمة ولاكن لازم يبقى نفس رابط» ← الصفحة القديمة بسعر اللوحة 5,800
  "bulb-camera-360": { product: "bulb-camera-360", price: 5800, off: true },
};

// الرابط /lp/<id> تاع صفحة مطفية ← صفحة المنتج اللي يورّيها فبلاصتها (null إذا الصفحة شاعلة ولا ما كانتش)
export function oldPageFor(lp: string): string | null {
  const page = Object.hasOwn(pages, lp) ? pages[lp] : null;
  return page?.off ? `/products/${page.product}` : null;
}

// السعر المشطوب تاع صفحة الهبوط (null إذا ما كانش ولا ماهوش أكبر من السعر)
export function landingCompareAt(lp: string): number | null {
  const page = Object.hasOwn(pages, lp) ? pages[lp] : null;
  return page?.compareAt && page.compareAt > page.price ? page.compareAt : null;
}

// السعر الخاص إذا الطلبية جات من صفحة هبوط تاع نفس المنتج (المنتجات اللي فيهم أنواع ما يتبدّلوش)
export function landingPrice(lp: unknown, p: { slug: string; variants: unknown[] }): number | null {
  if (typeof lp !== "string" || !Object.hasOwn(pages, lp)) return null;
  const page = pages[lp];
  return !page.off && page.product === p.slug && !p.variants.length ? page.price : null;
}

// كارطة المنتج فالمتجر (الأقسام، الرئيسية، البحث، «منتجات أخرى») تودّي لصفحة الهبوط وتبيّن سعرها، باش الزبون يشوف سعر واحد.
// صفحة المنتج العادية (/products/…) تبقى بسعر اللوحة للروابط القدام.
export function landingFor(slug: string, variants: unknown[] = []): { href: string; price: number; compareAt: number | null } | null {
  if (variants.length) return null;
  for (const [id, page] of Object.entries(pages)) if (!page.off && page.product === slug) return { href: `/lp/${id}`, price: page.price, compareAt: landingCompareAt(id) };
  return null;
}
