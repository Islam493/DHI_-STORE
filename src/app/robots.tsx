import type { MetadataRoute } from "next";
import { store } from "@/lib/config";

// .tsx: نسخة Cloudflare تبني غير ملفات tsx (الـ API يخدم وحدو فـ worker)
export const dynamic = "force-static";

export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: "*", allow: "/", disallow: ["/api/", "/thank-you"] }, sitemap: `${store.url}/sitemap.xml` };
}
