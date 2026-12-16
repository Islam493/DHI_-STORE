import Link from "next/link";
import Logo from "@/components/Logo";
import Footer from "@/components/Footer";
import Pixels from "@/components/Pixels";
import PageViews from "@/components/PageViews";
import { IconPhone, IconWhatsapp } from "@/components/SocialIcons";
import { contacts, getSettings } from "@/lib/settings";

// صفحات الهبوط تاع الإعلانات: نفس البراند تاع المتجر، بلا قائمة ولا أقسام باش الزبون يبقى مركّز على الطلبية.
// الواتساب فوق فالراس (ماشي زر عايم) باش ما يغطيش زر «أكّد الطلبية».
export default async function LandingLayout({ children }: { children: React.ReactNode }) {
  const c = contacts(await getSettings());
  const phone = c.phones[0];
  const wa = c.whatsapps[0];
  return (
    <>
      <header className="sticky top-0 z-40 border-b border-line bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-2 px-3 sm:px-4">
          <Link href="/" prefetch={false} aria-label="DHI Electronics" className="shrink-0"><Logo compact size={34} /></Link>
          <div className="flex items-center gap-2">
            {wa && (
              <a href={`${wa.href}?text=${encodeURIComponent("السلام عليكم، عندي سؤال على كاميرا اللمبة")}`} target="_blank" rel="noopener noreferrer"
                className="flex items-center gap-1.5 rounded-full bg-wa px-3 py-2 text-sm font-bold text-white hover:brightness-95">
                <IconWhatsapp className="size-4" /><span className="hidden min-[360px]:inline">واتساب</span>
              </a>
            )}
            {phone && <a href={phone.href} aria-label="اتصل بنا" className="grid size-10 place-items-center rounded-full bg-soft text-brand"><IconPhone className="size-4" /></a>}
          </div>
        </div>
      </header>
      <main>{children}</main>
      <Footer />
      <Pixels />
      <PageViews />
    </>
  );
}
