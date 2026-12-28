// صفحة وحدة جاهزة لكل الروابط («_»)، والرقم يتقرا من الرابط (useRouteId)
export function generateStaticParams() { return [{ id: "_" }, { id: "new" }]; }
export default function Layout({ children }: { children: React.ReactNode }) { return children; }
