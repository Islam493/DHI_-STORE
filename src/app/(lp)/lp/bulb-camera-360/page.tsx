import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import BuyBar from "@/components/BuyBar";
import ContactBlock from "@/components/ContactBlock";
import Faq from "@/components/Faq";
import GuideVideo from "@/components/GuideVideo";
import OrderForm from "@/components/OrderForm";
import Reveal from "@/components/Reveal";
import Reviews from "@/components/Reviews";
import Trust from "@/components/Trust";
import ViewTracker from "@/components/ViewTracker";
import { getProduct, isLow, isOut, type Product } from "@/lib/catalog";
import { formatPrice } from "@/lib/config";
import { landingPrice } from "@/lib/landing-pages";
import { getSettings, getWilayas } from "@/lib/settings";
import { getReviews } from "@/lib/reviews";

// صفحة هبوط خاصة بكاميرا اللمبة (للإعلانات): الزاوية «دارك في صبعك 👆» كيما الإعلان.
// المنتج والمخزون من اللوحة (bulb-camera-360)، بصح السعر خاص بهاذ الصفحة (5,900 فـ landing-pages.ts، يتحسب فالسيرفر).
// كل الصور والفيديو (بلا صوت) من الفيديوهات اللي بعث صاحب المتجر: public/lp/bulb-camera-360/
const SLUG = "bulb-camera-360";
const A = "/lp/bulb-camera-360";

export async function generateMetadata(): Promise<Metadata> {
  const p = await getProduct(SLUG);
  if (!p) return {};
  const title = "كاميرا لمبة ذكية 360° — دارك في صبعك";
  const description = "حطّها في بلاصة اللمبة، وشوف دارك وهدر معاها من تيليفونك وين ما كنت. 360°، رؤية ليلية، إنذار. الدفع عند الاستلام، توصيل لـ 58 ولاية.";
  return {
    title, description,
    alternates: { canonical: A },
    openGraph: { title, description, url: `${A}`, images: [`${A}/hero.webp`] },
  };
}

const features = [
  { icon: "💡", title: "فبلاصة اللمبة", text: "تتلوّى فدويّة لمبة عادية: بلا كوابل، بلا تقب، بلا تقني." },
  { icon: "🔄", title: "360° و 90°", text: "تدور على روحها وتطلع وتهبط: ما تخلّي حتى ركنة." },
  { icon: "🎥", title: "جودة Full HD", text: "صورة واضحة تشوف بيها كل تفصيلة." },
  { icon: "🌙", title: "رؤية ليلية", text: "تشوف كلشي حتى فالظلام." },
  { icon: "🔔", title: "إشعار + تتبع", text: "كي تشوف بنادم تبعثلك إشعار فتيليفونك، وتتبعو بالحركة." },
  { icon: "🚨", title: "الإنذار", text: "تشعلو انت من تيليفونك، والسيرانة تخوّف الغريب." },
  { icon: "🎙️", title: "تهدر وتسمع", text: "صوت فالجهتين: تسمعهم ويسمعوك." },
  { icon: "📶", title: "Wi-Fi + تطبيق", text: "تربطها بالويفي تاع الدار وتتحكم فيها من تيليفونك وين ما كنت." },
];

const steps = [
  { img: `${A}/step1.webp`, title: "تنحّي اللمبة العادية", text: "من الدويّة اللي فالسقف ولا فالحيط." },
  { img: `${A}/step2.webp`, title: "تلوّي الكاميرا فبلاصتها", text: "كيما تبدّل لمبة: ما تحتاج حتى خيط." },
  { img: `${A}/step3.webp`, title: "تربطها بالويفي والتطبيق", text: "وتولّي تشوف دارك من تيليفونك." },
];

const worries = [
  { icon: "👶", text: "الصغار واش راهم يديرو؟" },
  { icon: "👵", text: "الوالدة وحدها… لاباس عليها؟" },
  { icon: "🏪", text: "الحانوت مسكّر… وانت بعيد عليه." },
];

const photos = [
  { img: `${A}/lens.webp`, text: "العدسة والأضواء" },
  { img: `${A}/tilt.webp`, text: "تدور وتطلع وتهبط" },
  { img: `${A}/base.webp`, text: "تتلوّى كيما اللمبة" },
  { img: `${A}/mounted.webp`, text: "مركّبة فالسقف" },
];

const uses = ["🏠 الدار", "🏪 الحانوت", "🏢 المكتب", "🚪 المدخل", "🚗 الكاراج"];

const extraFaqs = [
  { q: "كيفاش نركّبها؟", a: "تنحّي اللمبة العادية، تلوّي الكاميرا فبلاصتها، وتربطها بالويفي والتطبيق تاعها. ما تحتاج لا كوابل لا تقني." },
  { q: "تشوف فالليل؟", a: "إيه، فيها رؤية ليلية: تشوف كلشي حتى فالظلام." },
  { q: "تعلمني كي يدخل حد؟", a: "إيه، كي تشوف بنادم تبعثلك إشعار فالتطبيق. تحلّو وتشوف لايف، وتهدر معاه ولا تشعل الإنذار من تيليفونك." },
  { q: "نقدر نحرّكها من التيليفون؟", a: "إيه، تحرّك صبعك فالتطبيق وهي تدور 360° وتطلع وتهبط 90°." },
];

export default async function BulbLanding() {
  const p = await getProduct(SLUG);
  if (!p) notFound();
  const [wilayas, settings, productReviews] = await Promise.all([getWilayas(), getSettings(), getReviews(p.id)]);
  const L = p.landing;
  const out = isOut(p);
  // السعر تاع الصفحة (نفسو اللي يتحسب فالطلبية)، بلا سعر مشطوب وبلا عروض
  const unit = landingPrice(SLUG, p) ?? p.price;
  const before = p.compareAtPrice && p.compareAtPrice > unit ? p.compareAtPrice : null;
  const lpProduct: Product = { ...p, price: unit, compareAtPrice: before, offers: [], images: [`${A}/hero.webp`, ...p.images] };
  const price = formatPrice(unit);
  const compare = before ? formatPrice(before) : undefined;
  // آراء حقيقية برك (من اللوحة)، وكي يكونو مخبيين فاللوحة يقعدو مخبيين
  const reviewsOn = L?.hideReviews !== true && productReviews.length > 0;
  const seen = new Set<string>();
  const faqs = [...(L?.faqs || []), ...extraFaqs, ...settings.content.faqs].filter((f) => { if (seen.has(f.q)) return false; seen.add(f.q); return true; });
  const notes = L?.notes?.length ? L.notes : ["تخدم بالـ Wi-Fi: يلزم تكون عندك شبكة Wi-Fi فالمكان."];

  return (
    <div className="pb-28">
      <ViewTracker id={p.id} name={p.name} value={unit} />

      {/* 1. الهيرو: الزاوية تاع الإعلان + الصورة + السعر */}
      <section className="relative overflow-hidden bg-gradient-to-b from-navy to-navy-2 text-white">
        <div className="pointer-events-none absolute -left-24 -top-24 size-72 rounded-full bg-brand/30 blur-3xl" aria-hidden />
        <div className="pointer-events-none absolute -bottom-32 -right-20 size-80 rounded-full bg-sky-400/20 blur-3xl" aria-hidden />
        <div className="relative mx-auto grid max-w-6xl gap-6 px-4 pb-24 pt-6 md:grid-cols-2 md:grid-rows-[auto_1fr] md:gap-x-10 md:pb-28 md:pt-12">
          <div className="m-fadeup text-center md:col-start-1 md:row-start-1 md:text-right">
            <span className="inline-block rounded-full bg-white/10 px-3 py-1 text-xs font-bold text-sky-200 ring-1 ring-white/15">💡 كاميرا لمبة ذكية · Wi-Fi · 360°</span>
            <h1 className="mt-3 text-4xl font-extrabold leading-tight md:text-6xl">دارك في <span className="text-sky-300">صبعك</span> 👆</h1>
            <p className="mx-auto mt-3 max-w-md text-lg leading-8 text-white/85 md:mx-0">حطّها فبلاصة اللمبة… وشوف دارك، اسمعها، وهدر معاها من تيليفونك، <b className="text-white">وين ما كنت</b>.</p>
          </div>

          <div className="relative mx-auto w-full max-w-[16.5rem] md:col-start-2 md:row-span-2 md:row-start-1 md:max-w-sm md:self-center">
            <div className="absolute -inset-5 rounded-[3rem] bg-brand/35 blur-2xl" aria-hidden />
            {/* الصورة من الفيديو اللي بعث صاحب المتجر (الكاميرا فاليد) */}
            <div className="m-float relative aspect-[3/4] overflow-hidden rounded-[2rem] bg-white shadow-2xl ring-4 ring-white/15">
              <Image src={`${A}/hero.webp`} alt={p.name} fill priority sizes="(max-width:768px) 70vw, 384px" className="object-cover" />
              <span className="absolute right-3 top-3 flex items-center gap-1.5 rounded-full bg-sale px-3 py-1 text-xs font-extrabold shadow-lg">
                <span className="relative flex size-2"><span className="m-ping absolute inset-0 rounded-full bg-white" /><span className="relative size-2 rounded-full bg-white" /></span>LIVE
              </span>
            </div>
            <span className="absolute -left-4 top-1/3 rounded-2xl bg-brand px-3 py-2 text-lg font-extrabold shadow-lg">360°</span>
            <span className="absolute -right-4 bottom-20 rounded-full bg-white px-3 py-1.5 text-xs font-extrabold text-navy shadow-lg">🌙 رؤية ليلية</span>
            <span className="absolute -bottom-3 left-2 rounded-full bg-white px-3 py-1.5 text-xs font-extrabold text-navy shadow-lg">🎙️ تهدر وتسمع</span>
          </div>

          <div className="text-center md:col-start-1 md:row-start-2 md:text-right">
            <div className="flex flex-wrap items-baseline justify-center gap-3 md:justify-start">
              <span className="text-4xl font-extrabold md:text-5xl">{price}</span>
              {compare && <>
                <span className="text-lg text-white/60 line-through">{compare}</span>
                <span className="rounded-full bg-sale px-3 py-1 text-sm font-extrabold">وفّر {formatPrice(p.compareAtPrice! - unit)}</span>
              </>}
            </div>
            {p.freeShipping && <p className="mt-3 inline-flex items-center gap-2 rounded-2xl bg-ok/20 px-4 py-2 font-extrabold text-emerald-200 ring-1 ring-ok/40">🚚 التوصيل مجاني · لـ 58 ولاية</p>}
            {isLow(p) && <p className="mt-3 inline-block rounded-xl bg-amber-50 px-3 py-2 text-sm font-bold text-amber-800">⚠️ باقي {p.stock} برك فالمخزون</p>}
            <div className="mt-5 flex flex-col items-center gap-3 sm:flex-row md:justify-start">
              <a href="#order" className="cta-pulse w-full rounded-2xl bg-brand px-8 py-4 text-center text-lg font-extrabold transition hover:bg-brand-dark sm:w-auto">{out ? "تواصل معنا" : "اطلب الآن 👇"}</a>
              <a href="#video" className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-2.5 text-sm font-extrabold ring-1 ring-white/20 transition hover:bg-white/20">
                <span className="grid size-6 place-items-center rounded-full bg-white/20 text-xs">▶</span> شوفها تخدم (فيديو)
              </a>
            </div>
            <p className="mt-4 text-sm text-white/75">💵 تخلّص كي توصلك · 🚚 58 ولاية · 📞 نأكدو معاك بالتيليفون</p>
          </div>
        </div>
      </section>

      {/* 2. الفورميلار طالع فوق الهيرو: الزبون اللي جا من الإعلان يطلب طول */}
      <section className="relative z-10 mx-auto -mt-16 max-w-xl px-4">
        {out ? (
          <div id="order" className="scroll-mt-20 rounded-3xl border-2 border-sale/30 bg-white p-5 text-center shadow-xl">
            <p className="text-3xl">⛔</p>
            <p className="mt-2 text-lg font-extrabold text-navy">نفذ المخزون حاليا</p>
            <p className="mt-1 text-sm text-muted">راسلنا ونقولولك وقتاش ترجع، ولا نعاونوك تختار منتج آخر.</p>
            <div className="mt-4"><ContactBlock socials={false} compact /></div>
          </div>
        ) : <OrderForm product={lpProduct} wilayas={wilayas} lp={SLUG} />}
        <div className="mt-4"><Trust compact /></div>
      </section>

      {/* 3. الألم: قلبك يبقى فالدار */}
      <section className="mt-14 bg-soft py-14">
        <div className="mx-auto max-w-4xl px-4 text-center">
          <Reveal><h2 className="text-2xl font-extrabold leading-snug text-navy md:text-3xl">تخرج للخدمة الصباح… <span className="text-brand">وقلبك يبقى فالدار</span> 💭</h2></Reveal>
          <ul className="mx-auto mt-8 grid max-w-3xl gap-3 text-right md:grid-cols-3">
            {worries.map((w, k) => (
              <li key={w.text}>
                <Reveal delay={k * 120} className="h-full">
                  <div className="flex h-full items-center gap-3 rounded-2xl bg-white p-4 font-bold leading-7 text-navy shadow-sm ring-1 ring-line"><span className="text-2xl">{w.icon}</span>{w.text}</div>
                </Reveal>
              </li>
            ))}
          </ul>
          <Reveal delay={360}><p className="mt-8 text-xl font-extrabold text-navy md:text-2xl">دركا… <span className="rounded-xl bg-brand px-2 text-white">الدار كاملة فجيبك</span> 📱</p></Reveal>
        </div>
      </section>

      {/* 4. صبعك هنا ← الكاميرا تدور تما (كيما هوك الإعلان) */}
      <section className="mx-auto max-w-5xl px-4 py-14">
        <Reveal><h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">صبعك هنا… والكاميرا تدور فدارك 👆</h2></Reveal>
        <div className="mt-8 grid grid-cols-2 items-center gap-3 md:gap-6">
          <Reveal>
            <figure className="overflow-hidden rounded-3xl bg-white shadow-lg ring-1 ring-line">
              <div className="relative aspect-[4/5]"><Image src={`${A}/control.webp`} alt="التحكم فالكاميرا من التطبيق" fill sizes="(max-width:768px) 45vw, 480px" className="object-cover" /></div>
              <figcaption className="p-3 text-center text-sm font-extrabold text-navy">📱 تيليفونك</figcaption>
            </figure>
          </Reveal>
          <Reveal delay={150}>
            <figure className="overflow-hidden rounded-3xl bg-white shadow-lg ring-1 ring-line">
              <div className="relative aspect-[4/5]">
                <Image src={`${A}/ceiling.webp`} alt="كاميرا اللمبة فالسقف" fill sizes="(max-width:768px) 45vw, 480px" className="object-cover" />
                <span className="absolute left-2 top-2 rounded-full bg-sale px-2 py-0.5 text-[11px] font-extrabold text-white">● LIVE</span>
              </div>
              <figcaption className="p-3 text-center text-sm font-extrabold text-navy">🏠 دارك</figcaption>
            </figure>
          </Reveal>
        </div>
        <p className="mx-auto mt-6 max-w-xl text-center leading-8 text-muted">تحرّك صبعك فالتطبيق، وهي تدور <b className="text-navy">360°</b> وتطلع وتهبط <b className="text-navy">90°</b>… ما تخلّي حتى ركنة.</p>
      </section>

      {/* 5. الفيديو (بلا صوت، الكتابة فيه) */}
      <section id="video" className="scroll-mt-16 bg-gradient-to-b from-navy to-navy-2 py-14 text-white">
        <div className="mx-auto grid max-w-5xl items-center gap-8 px-4 md:grid-cols-2">
          <div className="text-center md:text-right">
            <h2 className="text-2xl font-extrabold md:text-3xl">شوفها تخدم ▶</h2>
            <p className="mt-3 leading-8 text-white/80">من التركيب حتى التحكم من التيليفون: كيفاش تتركب فبلاصة اللمبة، كيفاش تدور، الرؤية الليلية، التتبع والإنذار.</p>
            <a href="#order" className="mt-6 hidden rounded-2xl bg-brand px-8 py-4 text-lg font-extrabold transition hover:bg-brand-dark md:inline-block">اطلب الآن — {price}</a>
          </div>
          <GuideVideo src={`${A}/demo.mp4`} poster={`${A}/demo.webp`} title={`فيديو ${p.name}`} />
        </div>
      </section>

      {/* 6. المميزات */}
      <section className="py-14">
        <div className="mx-auto max-w-6xl px-4">
          <h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">كلشي فلمبة وحدة ✨</h2>
          <p className="mt-2 text-center text-sm text-muted">8 حوايج تريّحلك بالك</p>
          <div className="mt-8 grid grid-cols-2 gap-3 md:gap-4 lg:grid-cols-4">
            {features.map((f, k) => (
              <Reveal key={f.title} delay={(k % 4) * 90}>
                <div className="h-full rounded-3xl bg-white p-4 shadow-sm ring-1 ring-line transition hover:-translate-y-1 hover:shadow-lg md:p-5">
                  <span className="grid size-11 place-items-center rounded-2xl bg-brand/10 text-2xl">{f.icon}</span>
                  <h3 className="mt-3 font-extrabold text-navy">{f.title}</h3>
                  <p className="mt-1 text-sm leading-6 text-muted">{f.text}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* 6ب. الصور من الفيديوهات */}
      <section className="mx-auto max-w-5xl px-4 pb-14">
        <h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">📸 شوفها من قريب</h2>
        <div className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4 md:gap-4">
          {photos.map((ph, k) => (
            <Reveal key={ph.img} delay={(k % 4) * 90}>
              <figure className="overflow-hidden rounded-3xl bg-white shadow-sm ring-1 ring-line">
                <div className="relative aspect-[4/5]"><Image src={ph.img} alt={ph.text} fill sizes="(max-width:768px) 50vw, 256px" className="object-cover" /></div>
                <figcaption className="p-2.5 text-center text-sm font-bold text-navy">{ph.text}</figcaption>
              </figure>
            </Reveal>
          ))}
        </div>
      </section>

      {/* 7. الليل */}
      <section className="mx-auto max-w-5xl px-4">
        <div className="grid items-center gap-6 overflow-hidden rounded-[2rem] bg-[#0a1424] text-white md:grid-cols-2">
          <div className="relative aspect-[4/5] md:aspect-auto md:h-full md:min-h-[22rem]">
            <Image src={`${A}/night.webp`} alt="الرؤية الليلية من التيليفون" fill sizes="(max-width:768px) 100vw, 512px" className="object-cover" />
          </div>
          <div className="p-6 text-center md:p-10 md:text-right">
            <p className="text-4xl">🌙</p>
            <h2 className="mt-3 text-2xl font-extrabold md:text-3xl">وفالليل؟ تشوف كلشي</h2>
            <p className="mt-3 leading-8 text-white/80">بالرؤية الليلية تشوف دارك حتى والضو مطفي. وإذا تحرّك حد، تبعثلك إشعار وتتبعو… <b className="text-white">ومن تيليفونك تشعل الإنذار</b> 🚨</p>
          </div>
        </div>
      </section>

      {/* 8. التركيب فـ 3 خطوات */}
      <section className="mx-auto max-w-5xl px-4 py-14">
        <h2 className="text-center text-2xl font-extrabold text-navy md:text-3xl">تتركب فدقايق 🔧</h2>
        <p className="mt-2 text-center text-sm text-muted">بلا كوابل، بلا تقب الحيوط، بلا تقني</p>
        <ol className="mt-8 grid gap-4 md:grid-cols-3">
          {steps.map((s, k) => (
            <li key={s.title}>
            <Reveal delay={k * 120} className="h-full">
              <div className="flex h-full items-center gap-4 overflow-hidden rounded-3xl bg-white p-3 shadow-sm ring-1 ring-line md:flex-col md:items-stretch md:p-0">
                <div className="relative aspect-[4/5] w-28 shrink-0 overflow-hidden rounded-2xl md:w-full md:rounded-none">
                  <Image src={s.img} alt={s.title} fill sizes="(max-width:768px) 112px, 320px" className="object-cover" />
                  <span className="absolute right-2 top-2 grid size-8 place-items-center rounded-full bg-brand text-sm font-extrabold text-white shadow">{k + 1}</span>
                </div>
                <div className="md:p-4">
                  <h3 className="font-extrabold text-navy">{s.title}</h3>
                  <p className="mt-1 text-sm leading-6 text-muted">{s.text}</p>
                </div>
              </div>
            </Reveal>
            </li>
          ))}
        </ol>
        <p className="mt-6 text-center text-lg font-extrabold text-ok">✅ وخلاص!</p>
        <p className="mt-1 text-center text-sm text-muted">إذا تحتاج معاونة فالربط، كلّمنا على الواتساب.</p>
      </section>

      {/* 9. وين تحطها */}
      <section className="bg-soft py-12">
        <div className="mx-auto max-w-4xl px-4 text-center">
          <h2 className="text-2xl font-extrabold text-navy md:text-3xl">وين كاين لمبة… كاينة كاميرا 💡</h2>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {uses.map((u) => <span key={u} className="rounded-full bg-white px-4 py-2 font-bold text-navy shadow-sm ring-1 ring-line">{u}</span>)}
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-6xl space-y-14 px-4 py-14">
        {/* 10. آراء حقيقية (غير إذا كاينين فاللوحة) */}
        {reviewsOn && <Reviews reviews={productReviews} title="آراء الزبائن على هاد المنتج" />}

        {/* 11. قبل ما تطلب + الأسئلة */}
        <section className="grid gap-6 lg:grid-cols-[1fr_1.4fr]">
          <div className="h-fit rounded-3xl bg-amber-50 p-5 ring-1 ring-amber-200">
            <h2 className="font-extrabold text-amber-900">📌 قبل ما تطلب</h2>
            <ul className="mt-2 space-y-2 text-sm leading-6 text-amber-900">{notes.map((n) => <li key={n}>• {n}</li>)}</ul>
          </div>
          <div>
            <h2 className="mb-4 text-2xl font-extrabold text-navy">❓ أسئلة متكررة</h2>
            <Faq items={faqs} />
          </div>
        </section>

        {/* 12. الثقة */}
        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-3xl bg-white p-5 ring-1 ring-line">
            <p className="text-2xl">🚚</p><h3 className="mt-2 font-extrabold text-navy">التوصيل</h3>
            <ul className="mt-2 space-y-1 text-sm leading-6 text-muted">{settings.content.delivery.slice(0, 3).map((l) => <li key={l}>• {l}</li>)}</ul>
            <Link href="/policies/shipping" className="mt-2 inline-block text-sm font-bold text-brand">أسعار التوصيل ←</Link>
          </div>
          <div className="rounded-3xl bg-white p-5 ring-1 ring-line">
            <p className="text-2xl">🔄</p><h3 className="mt-2 font-extrabold text-navy">الإرجاع{settings.content.warranty ? " والضمان" : ""}</h3>
            <ul className="mt-2 space-y-1 text-sm leading-6 text-muted">
              {settings.content.returns.slice(0, 2).map((l) => <li key={l}>• {l}</li>)}
              {settings.content.warranty && <li>• 🛡️ {settings.content.warranty}</li>}
            </ul>
            <Link href="/policies/returns" className="mt-2 inline-block text-sm font-bold text-brand">التفاصيل ←</Link>
          </div>
          <div className="rounded-3xl bg-white p-5 ring-1 ring-line">
            <p className="text-2xl">💬</p><h3 className="mt-2 font-extrabold text-navy">عندك سؤال؟</h3>
            <p className="mt-2 text-sm leading-6 text-muted">فريق DHI Electronics يجاوبك قبل وبعد الطلب.</p>
            <div className="mt-3"><ContactBlock socials={false} compact /></div>
          </div>
        </section>

        {/* 13. آخر دعوة */}
        <section className="overflow-hidden rounded-[2rem] bg-gradient-to-l from-navy to-navy-2 p-6 text-white md:p-10">
          <div className="grid items-center gap-6 md:grid-cols-[1fr_auto]">
            <div>
              <p className="text-2xl font-extrabold leading-snug md:text-3xl">خلّي دارك فصبعك 👆</p>
              <p className="mt-2 text-lg font-bold text-white/85">{p.name}</p>
              <p className="mt-2 text-white/75">💵 الدفع عند الاستلام · 🚚 توصيل لـ 58 ولاية · 📞 نتصلو بيك نأكدو قبل ما نبعثو</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-extrabold">{price}</p>
              {compare && <p className="text-sm text-white/60 line-through">{compare}</p>}
              <a href="#order" className="cta-pulse mt-3 inline-block rounded-2xl bg-brand px-8 py-4 text-lg font-extrabold">{out ? "تواصل معنا" : "اطلب الآن"}</a>
            </div>
          </div>
        </section>
      </div>

      <BuyBar
        title={out ? "نفذ المخزون" : "اطلب الآن"}
        sub={out ? "راسلنا على الواتساب" : p.freeShipping ? "🚚 توصيل مجاني · 💵 الدفع عند الاستلام" : "💵 الدفع عند الاستلام"}
        price={price}
        compare={compare}
      />
    </div>
  );
}
