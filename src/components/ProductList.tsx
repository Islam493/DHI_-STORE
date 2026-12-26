"use client";
import { useSearchParams } from "next/navigation";
import ProductGrid from "./ProductGrid";
import { categories } from "@/lib/categories";
import type { Product } from "@/lib/catalog";
import { searchProducts, sortProducts, type SortKey } from "@/lib/product-list";

const SORTS: SortKey[] = ["featured", "price-asc", "price-desc", "discount"];

// الصفحة تتبنى مرة وحدة (سريعة وباطل)، والترتيب والبحث يتحسبو فالتيليفون من الرابط (?q= &cat= &sort=)
export default function ProductList({ products, base }: { products: Product[]; base: string }) {
  const sp = useSearchParams();
  const sort = SORTS.find((s) => s === sp.get("sort")) ?? "featured";
  if (base !== "/search") return <ProductGrid products={sortProducts(products, sort)} base={base} sort={sort} />;
  const q = (sp.get("q") || "").slice(0, 60);
  const cat = categories.find((c) => c.slug === sp.get("cat"))?.slug;
  const list = sortProducts(searchProducts(cat ? products.filter((p) => p.category === cat) : products, q), sort);
  return (
    <>
      <h1 className="mb-4 text-3xl font-extrabold text-navy">{q ? `نتائج البحث: «${q}»` : "كل المنتجات"}</h1>
      <form action="/search" className="mb-5 flex gap-2">
        {cat && <input type="hidden" name="cat" value={cat} />}
        <input key={q} name="q" defaultValue={q} aria-label="قلّب على منتج" placeholder="🔍 قلّب: كاميرا 4G، رؤية ليلية، شمسية..." className="min-w-0 flex-1 rounded-2xl border border-line bg-white px-4 py-3 outline-none focus:border-brand focus:ring-4 focus:ring-brand/15" />
        <button className="rounded-2xl bg-brand px-5 font-bold text-white">بحث</button>
      </form>
      <ProductGrid products={list} base={base} q={q || undefined} cat={cat} sort={sort} />
    </>
  );
}
