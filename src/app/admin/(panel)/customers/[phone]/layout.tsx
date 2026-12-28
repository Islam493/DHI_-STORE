// صفحة وحدة جاهزة لكل الروابط («_»)، والرقم يتقرا من الرابط (useRouteId)
export function generateStaticParams() { return [{ phone: "_" }]; }
export default function Layout({ children }: { children: React.ReactNode }) { return children; }
