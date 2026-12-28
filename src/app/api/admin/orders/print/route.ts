import { NextResponse } from "next/server";
import { dbSelect } from "@/lib/db";
import { fail, guard } from "@/lib/admin-api";
import type { Order } from "@/lib/order-types";
import { contacts, getSettings } from "@/lib/settings";

export const dynamic = "force-dynamic";

// الطلبيات المختارة للطباعة
export async function GET(req: Request) {
  const g = await guard("orders.view"); if (g) return g;
  try {
    const ids = (new URL(req.url).searchParams.get("ids") || "").split(",").map((x) => x.trim()).filter(Boolean).slice(0, 200);
    const orders = ids.length ? await dbSelect<Order>("orders", { in: { id: ids }, order: ["created_at", "asc"], limit: 200 }, { fresh: true }) : [];
    return NextResponse.json({ orders, phones: contacts(await getSettings()).phones });
  } catch (e) { return fail(e); }
}
