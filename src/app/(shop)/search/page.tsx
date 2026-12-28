import type { Metadata } from "next";
import { Suspense } from "react";
import ProductGrid from "@/components/ProductGrid";
import ProductList from "@/components/ProductList";
import { getProducts, sortProducts } from "@/lib/catalog";
import { slimProduct } from "@/lib/slim-product";

export const metadata: Metadata = { title: "كل المنتجات", description: "كاميرات المراقبة وأجهزة الأمان الذكية — DHI Electronics", alternates: { canonical: "/search" } };

export default async function Search() {
  const list = sortProducts(await getProducts(), "featured").map(slimProduct);
  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <Suspense fallback={<><h1 className="mb-4 text-3xl font-extrabold text-navy">كل المنتجات</h1><div className="mb-5 h-[50px] rounded-2xl border border-line bg-white" /><ProductGrid products={list} base="/search" sort="featured" /></>}>
        <ProductList products={list} base="/search" />
      </Suspense>
    </div>
  );
}
