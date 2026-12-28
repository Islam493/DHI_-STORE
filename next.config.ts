import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    // صور المنتجات المرفوعة من لوحة التحكم (Supabase Storage)
    remotePatterns: [{ protocol: "https", hostname: "*.supabase.co", pathname: "/storage/v1/object/public/**" }],
  },
};

// Cloudflare (باطل): الصفحات ملفات جاهزة، والـ API وmiddleware (ملفات .ts) يخدمو فـ cloudflare/worker.ts
const cloudflare: NextConfig = {
  output: "export",
  pageExtensions: ["tsx", "jsx"], // زوج باش Next ما يغلطش (نوع واحد برك يطيّح البناء)
  env: { DHI_IMAGES: process.env.DHI_IMAGES || "{}", NEXT_PUBLIC_DHI_HOST: "cloudflare" },
  images: { loader: "custom", loaderFile: "./cloudflare/image-loader.ts", deviceSizes: [640, 828, 1080], imageSizes: [96, 192, 384] },
};

export default process.env.DHI_HOST === "cloudflare" ? cloudflare : nextConfig;
