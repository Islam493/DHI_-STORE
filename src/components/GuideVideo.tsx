"use client";
import { useEffect, useRef, useState } from "react";

// فيديو طريقة الاستعمال: ما يتشارجاش حتى يقرب الزبون ليه (نوفّرو الإنترنت)،
// يخدم وحدو بلا صوت كي يبان، ويحبس كي يخرج من الشاشة. الأزرار ظاهرين باش يرجع ولا يحل الصوت.
export default function GuideVideo({ src, poster, title }: { src: string; poster: string; title: string }) {
  const ref = useRef<HTMLVideoElement>(null);
  const [load, setLoad] = useState(false);

  useEffect(() => {
    const v = ref.current;
    if (!v) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches
      || (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData === true;
    const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setLoad(true); near.disconnect(); } }, { rootMargin: "400px" });
    const seen = new IntersectionObserver(([e]) => {
      if (e.intersectionRatio >= 0.5) {
        if (calm) return;
        v.muted = true;
        v.play().catch(() => {});
      } else if (!v.paused) v.pause();
    }, { threshold: [0, 0.5] });
    near.observe(v);
    seen.observe(v);
    return () => { near.disconnect(); seen.disconnect(); };
  }, []);

  return (
    <div className="relative mx-auto w-full max-w-[320px]">
      <div className="absolute -inset-4 rounded-[2.6rem] bg-brand/30 blur-2xl" aria-hidden />
      <div className="relative overflow-hidden rounded-[2.2rem] bg-navy shadow-2xl ring-[6px] ring-white/15">
        <video
          ref={ref}
          className="block aspect-[9/16] w-full bg-navy object-cover"
          src={load ? src : undefined}
          poster={poster}
          preload="none"
          controls
          muted
          loop
          playsInline
          aria-label={title}
        />
      </div>
    </div>
  );
}
