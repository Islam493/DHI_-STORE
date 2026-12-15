"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { categories } from "@/lib/categories";

// شريط الأقسام (تيليفون): يبان فالمتجر، ويتخبى فصفحة المنتج باش الزبون ما يتلهاش ويبقى مركّز على الطلبية
export default function CategoryChips() {
  const path = usePathname() || "";
  if (path.startsWith("/products/")) return null;
  return (
    <nav className="no-scrollbar flex gap-2 overflow-x-auto px-4 pb-3 text-sm md:hidden">
      {categories.map((c) => (
        <Link key={c.slug} href={`/category/${c.slug}`} className="shrink-0 rounded-full border border-line bg-soft px-3 py-1.5 font-semibold text-navy">
          {c.icon} {c.short}
        </Link>
      ))}
    </nav>
  );
}
