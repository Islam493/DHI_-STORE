#!/usr/bin/env python3
"""أقصى ثمن للطلبية قبل الخسارة، والربح على كل 100 طلبية (دفع عند الاستلام).

cost = تكلفة الحبّة واصلة لعندك بالدينار (سلعة + شحن + ديوانة).
النسب: 0.5 تعني 50%. التوصيل يخلّصو الزبون، لهذا ما هوش محسوب.
"""
import argparse

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--price", type=float, required=True, help="سومة البيع دج")
a.add_argument("--cost", type=float, required=True, help="التكلفة واصلة دج")
a.add_argument("--ship", type=float, required=True, help="نسبة الطلبيات اللي تتبعث")
a.add_argument("--ret", type=float, default=0.20, help="نسبة اللي يرجعو من المبعوثين (تقدير)")
a.add_argument("--return-fee", type=float, default=300, help="ثمن الرجوع دج (تقدير)")
a.add_argument("--pack", type=float, default=100, help="التغليف دج (تقدير)")
a.add_argument("--fx", type=float, default=255, help="دج للدولار (سوق موازي، شوف التاريخ)")
a.add_argument("--cpo", type=float, nargs="*", default=[1, 2, 3, 4], help="ثمن الطلبية بالدولار")
o = a.parse_args()
for n in ("ship", "ret"):
    if not 0 <= getattr(o, n) <= 1:
        a.error(f"--{n} لازم بين 0 و 1")

sent = 100 * o.ship
paid = sent * (1 - o.ret)
before_ads = paid * (o.price - o.cost) - sent * o.ret * o.return_fee - sent * o.pack
print(f"هامش الحبّة: {o.price - o.cost:,.0f} دج ({100 * (o.price - o.cost) / o.price:.0f}%)")
print(f"من 100 طلبية: {sent:.0f} تتبعث، {paid:.1f} تتخلّص")
print(f"أقصى ثمن للطلبية قبل الخسارة: {before_ads / 100 / o.fx:.2f}$")
for c in o.cpo:
    p = before_ads - 100 * c * o.fx
    print(f"  الطلبية بـ {c:g}$ -> {'ربح' if p >= 0 else 'خسارة'} {abs(p):,.0f} دج على 100 طلبية")
