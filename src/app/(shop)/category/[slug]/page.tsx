import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import ProductGrid from "@/components/ProductGrid";
import ProductList from "@/components/ProductList";
import { categories, getCategory, productsIn, sortProducts } from "@/lib/catalog";
import { slimProduct } from "@/lib/slim-product";

type Props = { params: Promise<{ slug: string }> };

export function generateStaticParams() { return categories.map((c) => ({ slug: c.slug })); }

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const c = getCategory((await params).slug);
  return c ? { title: c.name, description: `${c.name} فالجزائر — توصيل لـ 58 ولاية والدفع عند الاستلام.`, alternates: { canonical: `/category/${c.slug}` } } : {};
}

export default async function CategoryPage({ params }: Props) {
  const c = getCategory((await params).slug);
  if (!c) notFound();
  const list = sortProducts(await productsIn(c.slug), "featured").map(slimProduct);
  const base = `/category/${c.slug}`;
  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <nav className="mb-2 text-sm text-muted"><Link href="/" className="hover:text-brand">الرئيسية</Link> / {c.name}</nav>
      <h1 className="mb-6 text-3xl font-extrabold text-navy">{c.icon} {c.name}</h1>
      <Suspense fallback={<ProductGrid products={list} base={base} sort="featured" />}><ProductList products={list} base={base} /></Suspense>
    </div>
  );
}
