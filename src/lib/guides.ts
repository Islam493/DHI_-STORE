import data from "@/data/product-guides.json";

// دليل الاستعمال تاع كل منتج (فيديو + كيفاش يخدم + الربط + الباتري + الكرطونة)، بالـ slug.
// يبان وحدو فصفحة المنتج كي يكون عندو دليل هنا. الحقائق غير من الكرطونة ودليل المصنع.
export type GuideStep = { img: string; title: string; text: string };
export type Guide = {
  video?: { src: string; poster: string; title: string; text: string; points: string[] };
  flow?: { title: string; sub?: string; steps: GuideStep[] };
  setup?: {
    title: string;
    sub?: string;
    steps: GuideStep[];
    tips?: { title: string; items: string[] };
    share?: { img?: string; title: string; text: string };
    help?: string;
  };
  power?: {
    title: string;
    img?: string;
    points: { icon: string; title: string; text: string }[];
    lights?: { color: "red" | "blue" | "off"; label: string; text: string }[];
    note?: string;
  };
  box?: { title: string; img: string; items: string[] };
  specs?: Record<string, string>; // مواصفات زايدة: يبانو فالمواصفات برك، ماشي فالمقارنة
  offerNotes?: Record<string, string>; // سطر تحت كل عرض (المفتاح = عدد القطع): علاش زوج ولا ثلاثة
  limited?: string; // «العرض محدود…»: يبان غير كي يكون سعر قديم مشطوب، وينتحى وحدو كي يخلاص التخفيض
};

const guides = data as unknown as Record<string, Guide>;

export const getGuide = (slug: string): Guide | undefined => guides[slug];
