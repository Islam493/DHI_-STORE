import type { Metadata } from "next";
import { Suspense } from "react";
import PrintView from "./PrintView";

export const metadata: Metadata = { title: "طباعة الطلبيات", robots: { index: false } };

export default function Print() {
  return <Suspense><PrintView /></Suspense>;
}
