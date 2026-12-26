"use client";
// صور مصغّرة وواجدة من قبل (build.mjs يصنعهم WebP فـ /_img). صورة ما نعرفوهاش ← نخلّيوها كيما هي
type Manifest = Record<string, [hash: string, widths: number[]]>;
const known = JSON.parse(process.env.DHI_IMAGES || "{}") as Manifest;

export default function loader({ src, width }: { src: string; width: number }) {
  const it = known[src];
  if (!it) return src;
  const w = it[1].find((x) => x >= width) ?? it[1][it[1].length - 1];
  return `/_img/${it[0]}-${w}.webp`;
}
