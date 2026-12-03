import Image from "next/image";
import ContactBlock from "./ContactBlock";
import GuideVideo from "./GuideVideo";
import Reveal from "./Reveal";
import type { Guide } from "@/lib/guides";

// دليل المنتج فصفحة المنتج: فيديو طريقة الاستعمال، كيفاش يخدم (لقطات حقيقية)، الربط خطوة بخطوة،
// الباتري، الكرطونة والمواصفات، ومن بعد دعوة للطلب. كل قسم يبان غير إذا كاين فالدليل.
const DOT = {
  red: "bg-red-500 shadow-[0_0_0_4px_rgba(239,68,68,.18)]",
  blue: "bg-brand shadow-[0_0_0_4px_rgba(47,128,237,.18)]",
  off: "bg-white ring-2 ring-line",
} as const;

export default function ProductGuide({ g, name, specs, price }: { g: Guide; name: string; specs?: Record<string, string>; price?: string }) {
  const short = name.split("–")[0].trim();
  const specList = Object.entries(specs || {});
  return (
    <>
      {/* 🎬 الفيديو */}
      {g.video && (
        <section id="how-to" className="scroll-mt-24 overflow-hidden bg-gradient-to-b from-navy to-navy-2 py-14 text-white">
          <div className="mx-auto grid max-w-5xl items-center gap-8 px-4 md:grid-cols-[1fr_320px] md:gap-12">
            <Reveal>
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-sm font-bold ring-1 ring-white/15">🎬 طريقة الاستعمال</span>
              <h2 className="mt-3 text-2xl font-extrabold leading-snug md:text-4xl md:leading-snug">{g.video.title}</h2>
              <p className="mt-3 leading-8 text-white/80 md:text-lg md:leading-9">{g.video.text}</p>
              <ul className="mt-6 hidden gap-3 sm:grid-cols-2 md:grid">
                {g.video.points.map((p) => <li key={p} className="rounded-2xl bg-white/10 px-4 py-3 font-bold ring-1 ring-white/10">{p}</li>)}
              </ul>
              {g.setup && <a href="#setup" className="mt-6 hidden items-center gap-2 rounded-2xl bg-white px-5 py-3 font-extrabold text-navy transition hover:bg-white/90 md:inline-flex">📋 الخطوات بالكتابة</a>}
            </Reveal>
            <Reveal delay={120}><GuideVideo src={g.video.src} poster={g.video.poster} title={`${g.video.title} — ${short}`} /></Reveal>
            <div className="md:hidden">
              <ul className="grid grid-cols-2 gap-2">
                {g.video.points.map((p) => <li key={p} className="rounded-2xl bg-white/10 px-3 py-3 text-sm font-bold ring-1 ring-white/10">{p}</li>)}
              </ul>
              {g.setup && <a href="#setup" className="mt-4 flex items-center justify-center gap-2 rounded-2xl bg-white px-5 py-3 font-extrabold text-navy">📋 الخطوات بالكتابة</a>}
            </div>
          </div>
        </section>
      )}

      {/* كيفاش يخدم: لقطات حقيقية */}
      {g.flow && (
        <section className="py-14">
          <div className="mx-auto max-w-6xl px-4">
            <h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">{g.flow.title}</h2>
            {g.flow.sub && <p className="mt-2 text-center text-sm text-muted">📱 {g.flow.sub}</p>}
            <div className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-4 md:gap-5">
              {g.flow.steps.map((s, k) => (
                <Reveal key={s.title} delay={(k % 4) * 110}>
                  <div className="h-full overflow-hidden rounded-3xl bg-white shadow-sm ring-1 ring-line">
                    <div className="relative aspect-[4/5] bg-soft">
                      <Image src={s.img} alt={`${short}: ${s.title}`} fill sizes="(max-width:768px) 50vw, 25vw" className="object-cover" />
                      <span className="absolute right-3 top-3 grid size-9 place-items-center rounded-full bg-brand text-lg font-extrabold text-white ring-4 ring-white/90">{k + 1}</span>
                    </div>
                    <div className="p-3 md:p-4">
                      <h3 className="font-extrabold text-navy md:text-lg">{s.title}</h3>
                      <p className="mt-1 text-sm leading-6 text-muted">{s.text}</p>
                    </div>
                  </div>
                </Reveal>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* الربط خطوة بخطوة */}
      {g.setup && (
        <section id="setup" className="scroll-mt-24 bg-soft py-14">
          <div className="mx-auto max-w-6xl px-4">
            <h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">📲 {g.setup.title}</h2>
            {g.setup.sub && <p className="mt-2 text-center text-muted">{g.setup.sub}</p>}
            <div className="mt-8 grid gap-3 md:grid-cols-2 md:gap-4">
              {g.setup.steps.map((s, k) => (
                <Reveal key={s.title} delay={(k % 2) * 100}>
                  <div className="flex h-full items-center gap-4 rounded-3xl bg-white p-3 shadow-sm ring-1 ring-line md:p-4">
                    <div className="relative size-28 shrink-0 overflow-hidden rounded-2xl bg-soft ring-1 ring-line md:size-32">
                      <Image src={s.img} alt={`${short}: ${s.title}`} fill sizes="128px" className="object-cover" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-extrabold text-brand">الخطوة {k + 1}</p>
                      <h3 className="mt-0.5 font-extrabold text-navy md:text-lg">{s.title}</h3>
                      <p className="mt-1 text-sm leading-6 text-muted">{s.text}</p>
                    </div>
                  </div>
                </Reveal>
              ))}
            </div>

            <div className="mt-6 grid gap-4 lg:grid-cols-3">
              {g.setup.tips && (
                <div className="rounded-3xl bg-amber-50 p-5 ring-1 ring-amber-200">
                  <h3 className="font-extrabold text-amber-900">⚠️ {g.setup.tips.title}</h3>
                  <ul className="mt-3 space-y-2 text-sm leading-6 text-amber-900">{g.setup.tips.items.map((t) => <li key={t} className="flex gap-2"><span>•</span><span>{t}</span></li>)}</ul>
                </div>
              )}
              {g.setup.share && (
                <div className="flex gap-4 rounded-3xl bg-white p-5 ring-1 ring-line">
                  {g.setup.share.img && (
                    <div className="relative size-24 shrink-0 overflow-hidden rounded-2xl bg-soft ring-1 ring-line">
                      <Image src={g.setup.share.img} alt={g.setup.share.title} fill sizes="96px" className="object-cover" />
                    </div>
                  )}
                  <div>
                    <h3 className="font-extrabold text-navy">👨‍👩‍👧 {g.setup.share.title}</h3>
                    <p className="mt-2 text-sm leading-6 text-muted">{g.setup.share.text}</p>
                  </div>
                </div>
              )}
              {g.setup.help && (
                <div className="rounded-3xl bg-white p-5 ring-1 ring-line">
                  <h3 className="font-extrabold text-navy">💬 نعاونوك</h3>
                  <p className="mt-2 text-sm leading-6 text-muted">{g.setup.help}</p>
                  <div className="mt-3"><ContactBlock socials={false} compact /></div>
                </div>
              )}
            </div>
          </div>
        </section>
      )}

      {/* الباتري */}
      {g.power && (
        <section className="py-14">
          <div className={`mx-auto grid max-w-6xl items-center gap-8 px-4 ${g.power.img ? "md:grid-cols-[0.9fr_1.1fr] md:gap-12" : ""}`}>
            {g.power.img && (
              <Reveal>
                <div className="relative mx-auto aspect-square w-full max-w-md overflow-hidden rounded-[2rem] bg-soft shadow-sm ring-1 ring-line">
                  <Image src={g.power.img} alt={`${short}: الشحن`} fill sizes="(max-width:768px) 100vw, 40vw" className="object-cover" />
                </div>
              </Reveal>
            )}
            <div>
              <h2 className="text-2xl font-extrabold leading-snug text-navy md:text-3xl">🔋 {g.power.title}</h2>
              <div className="mt-6 grid grid-cols-2 gap-3">
                {g.power.points.map((p, k) => (
                  <Reveal key={p.title} delay={(k % 2) * 100}>
                    <div className="h-full rounded-3xl bg-white p-3 shadow-sm ring-1 ring-line md:p-4">
                      <span className="grid size-10 place-items-center rounded-2xl bg-brand/10 text-xl">{p.icon}</span>
                      <h3 className="mt-3 text-sm font-extrabold text-navy md:text-base">{p.title}</h3>
                      <p className="mt-1 text-sm leading-6 text-muted">{p.text}</p>
                    </div>
                  </Reveal>
                ))}
              </div>
              {g.power.lights?.length ? (
                <div className="mt-4 rounded-3xl bg-soft p-4 ring-1 ring-line">
                  <p className="font-extrabold text-navy">💡 الأضواء تاعو، واش يحبو يقولو</p>
                  <ul className="mt-3 grid gap-2 sm:grid-cols-2">
                    {g.power.lights.map((l) => (
                      <li key={l.label + l.text} className="flex items-center gap-3 rounded-2xl bg-white px-3 py-2 text-sm ring-1 ring-line">
                        <span className={`size-3.5 shrink-0 rounded-full ${DOT[l.color]}`} aria-hidden />
                        <span><b className="text-navy">{l.label}:</b> <span className="text-muted">{l.text}</span></span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
              {g.power.note && <p className="mt-3 text-xs text-muted">ℹ️ {g.power.note}</p>}
            </div>
          </div>
        </section>
      )}

      {/* الكرطونة + المواصفات */}
      {(g.box || specList.length > 0) && (
        <section className="bg-soft py-14">
          <div className={`mx-auto grid max-w-6xl gap-4 px-4 md:gap-6 ${g.box && specList.length ? "md:grid-cols-2" : ""}`}>
            {g.box && (
              <div className="rounded-3xl bg-white p-5 ring-1 ring-line md:p-6">
                <h2 className="text-xl font-extrabold text-navy md:text-2xl">📦 {g.box.title}</h2>
                <div className="relative mt-4 aspect-[900/631] overflow-hidden rounded-2xl">
                  <Image src={g.box.img} alt={`${short}: واش كاين فالكرطونة`} fill sizes="(max-width:768px) 100vw, 50vw" className="object-contain" />
                </div>
                <ul className="mt-4 grid grid-cols-2 gap-2">
                  {g.box.items.map((i) => <li key={i} className="flex items-center gap-2 rounded-xl bg-soft px-3 py-2 text-sm font-bold text-navy"><span className="text-ok">✓</span>{i}</li>)}
                </ul>
              </div>
            )}
            {specList.length > 0 && (
              <div className="rounded-3xl bg-white p-5 ring-1 ring-line md:p-6">
                <h2 className="text-xl font-extrabold text-navy md:text-2xl">📋 المواصفات</h2>
                <dl className="mt-3 divide-y divide-line">
                  {specList.map(([k, v]) => (
                    <div key={k} className="flex items-start justify-between gap-4 py-3 text-sm">
                      <dt className="font-bold text-muted">{k}</dt>
                      <dd className="text-left font-extrabold text-navy">{v}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            )}
          </div>
        </section>
      )}

      {/* دعوة للطلب (ما تبانش كي يكون نفذ المخزون) */}
      {price && <section className="mx-auto max-w-6xl px-4 pt-10">
        <div className="flex flex-col items-center gap-4 rounded-[2rem] bg-brand/10 p-6 text-center ring-1 ring-brand/20 md:flex-row md:justify-between md:p-8 md:text-right">
          <div>
            <p className="text-xl font-extrabold text-navy md:text-2xl">ساهل، صح؟ 😉</p>
            <p className="mt-1 text-muted">اطلبو درك بـ <b className="text-brand">{price}</b>، وتخلّص كي يوصلك.</p>
          </div>
          <a href="#order" className="cta-pulse shrink-0 rounded-2xl bg-brand px-8 py-4 text-lg font-extrabold text-white">اطلب الآن</a>
        </div>
      </section>}
    </>
  );
}
