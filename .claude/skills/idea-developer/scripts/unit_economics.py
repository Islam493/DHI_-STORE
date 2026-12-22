#!/usr/bin/env python3
"""Money math for a business idea. Python standard library only.

  product   What is left from ONE delivered order, and the most an order may cost in ads.
  goal      Monthly profit goal -> orders a day, ad spend a day, capital needed. And the
            reverse: what the capital you really have can earn.
  saas      Monthly income goal -> paying customers needed at each price, or for a mix of
            prices, plus the ceiling that churn puts on growth.

Rates are shares between 0 and 1 (0.62, not 62). Mark guesses with --assumed so the output
never presents a guess as a fact. Add --json for machine-readable output.

Examples
  unit_economics.py product --price 4900 --cost 2300 --conf .62 --deliv .78 --cpa 1.2 --rate 254 \\
      --pack 150 --ret 400 --assumed conf,deliv
  unit_economics.py goal --goal 270000 --capital 400000 --fixed 45000 --price 4900 --cost 2300 \\
      --conf .62 --deliv .78 --cpa 1.2 --rate 254 --pack 150 --ret 400 --lead 5 --cover 10 --payout 7
  unit_economics.py saas --target 3000 --rate 254 --price 4900 9900 --cost-share .25 \\
      --churn .08 --new 12 --market 4000 --assumed cost-share,churn,new
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def share(name: str, value: float) -> float:
    if not 0 < value <= 1:
        raise ValueError(f"{name} must be a share between 0 and 1 (write 0.62, not 62); got {value}")
    return value


def unit(price, cost, conf, deliv, cpa, rate=1.0, ship=0.0, pack=0.0, ret=0.0):
    """Profit of one DELIVERED order. Everything lost on orders that never got that far
    (ads for unconfirmed orders, packing and return fees of refused parcels) is paid by it."""
    share("conf", conf), share("deliv", deliv)
    ads = cpa * rate / (conf * deliv)
    packing = pack / deliv
    returns = ret * (1 - deliv) / deliv
    before_ads = price - cost - ship - packing - returns
    return {
        "price": price, "goods": cost, "shipping": ship, "packing": packing, "returns": returns,
        "before_ads": before_ads, "ads": ads, "profit": before_ads - ads,
        "max_cost_per_order": max(0.0, before_ads) * conf * deliv / rate,
    }


def plan(goal, price, cost, conf, deliv, cpa, rate=1.0, ship=0.0, pack=0.0, ret=0.0,
         fixed=0.0, capital=0.0, lead=0.0, cover=0.0, payout=0.0, transit=3.0, days=30):
    """Goal -> daily work and the money that must be tied up. `payout` is how many days the
    courier keeps the cash, `lead` how long the supplier takes, `cover` the safety stock."""
    u = unit(price, cost, conf, deliv, cpa, rate, ship, pack, ret)
    if u["profit"] <= 0:
        return {"works": False, "unit": u}
    delivered = (goal + fixed) / u["profit"]
    orders = delivered / (conf * deliv) / days
    shipped = delivered / deliv / days
    ads_day = orders * cpa
    goods = shipped * cost * (cover + lead + transit + payout)
    ads_hold = ads_day * rate * (1 + transit + payout)
    needed = goods + ads_hold
    out = {"works": True, "unit": u, "delivered_per_month": delivered, "orders_per_day": orders,
           "shipped_per_day": shipped, "ads_per_day": ads_day, "capital_in_goods": goods,
           "capital_in_ads": ads_hold, "capital_needed": needed}
    if capital:
        part = min(1.0, capital / needed)
        out["with_your_capital"] = {"capital": capital, "covers": capital / needed,
                                    "orders_per_day": orders * part,
                                    "profit_per_month": delivered * part * u["profit"] - fixed}
    return out


def left_per_customer(price, cost_share=0.0, cost_each=0.0):
    return price * (1 - cost_share) - cost_each


def customers_needed(target_local, price, cost_share=0.0, cost_each=0.0):
    left = left_per_customer(price, cost_share, cost_each)
    return None if left <= 0 else math.ceil(target_local / left - 1e-9)


def ceiling(new_per_month, churn):
    """Customers stop growing when the ones who leave equal the ones who join."""
    return math.inf if churn == 0 else new_per_month / churn


def months_to(customers, new_per_month, churn):
    if new_per_month <= 0:
        return None
    if churn == 0:
        return math.ceil(customers / new_per_month)
    top = ceiling(new_per_month, churn)
    if customers >= top:
        return None
    return math.ceil(math.log(1 - customers / top) / math.log(1 - churn) - 1e-9)


def saas(target, prices=(), rate=1.0, cost_share=0.0, cost_each=0.0, churn=None, new=None,
         market=None, mix=()):
    if not 0 <= cost_share < 1:
        raise ValueError(f"cost-share must be between 0 and 1; got {cost_share}")
    if churn is not None and not 0 <= churn < 1:
        raise ValueError(f"churn must be between 0 and 1; got {churn}")
    goal = target * rate
    rows = []
    for p in prices:
        n = customers_needed(goal, p, cost_share, cost_each)
        row = {"price": p, "left_per_customer": left_per_customer(p, cost_share, cost_each), "customers": n}
        if n and market:
            row["share_of_market"] = n / market
        if n and churn is not None:
            row["leave_each_month"] = n * churn
            if new:
                row["months"] = months_to(n, new, churn)
        rows.append(row)
    out = {"target_local": goal, "rows": rows}
    if churn is not None and new:
        out["ceiling"] = ceiling(new, churn)
    if mix:
        n = sum(c for _, c in mix)
        revenue = sum(p * c for p, c in mix)
        kept = sum(left_per_customer(p, cost_share, cost_each) * c for p, c in mix)
        out["mix"] = {"customers": n, "revenue": revenue, "left_after_costs": kept, "covers_target": kept / goal}
    return out


# ---------- command line ----------

def money(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}"


def star(name, assumed):
    return " *" if name in assumed else ""


def show_unit(u, assumed):
    lines = ["One delivered order"]
    for key, label, sign, src in (("price", "sale price", "", "price"), ("goods", "goods", "-", "cost"),
                                  ("shipping", "shipping you pay", "-", "ship"), ("packing", "packing and confirming", "-", "pack"),
                                  ("returns", "refused parcels", "-", "ret"), ("ads", "ads", "-", "cpa")):
        if u[key]:
            lines.append(f"  {sign:1} {money(u[key]):>12}  {label}{star(src, assumed)}")
    lines.append(f"  = {money(u['profit']):>12}  left for you")
    lines.append(f"Most one order may cost in ads before you lose: {money(u['max_cost_per_order'])} (ad currency)")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    order = argparse.ArgumentParser(add_help=False)
    for n, need, h in (("price", True, "sale price"), ("cost", True, "cost of one unit, landed"),
                       ("conf", True, "share of orders confirmed"), ("deliv", True, "share of shipped parcels delivered"),
                       ("cpa", True, "ad cost of one order, in the ad currency"), ("rate", False, "local money you really pay for 1 unit of ad currency"),
                       ("ship", False, "shipping paid by the seller"), ("pack", False, "packing + confirmation per parcel"),
                       ("ret", False, "fee of one refused parcel")):
        order.add_argument(f"--{n}", type=float, required=need, default=None if need else (1.0 if n == "rate" else 0.0), help=h)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--assumed", default="", help="comma list of inputs that are guesses, e.g. conf,cpa")
    common.add_argument("--json", action="store_true")
    sub.add_parser("product", parents=[order, common], help="profit of one delivered order")
    g = sub.add_parser("goal", parents=[order, common], help="goal -> orders, ads, capital")
    g.add_argument("--goal", type=float, required=True, help="net profit wanted per month")
    for n, d, h in (("fixed", 0, "fixed costs per month"), ("capital", 0, "capital you have"), ("lead", 0, "supplier days"),
                    ("cover", 0, "safety stock days"), ("payout", 0, "days the courier keeps the cash"), ("transit", 3, "days on the road")):
        g.add_argument(f"--{n}", type=float, default=float(d), help=h)
    s = sub.add_parser("saas", parents=[common], help="income goal -> customers")
    s.add_argument("--target", type=float, required=True, help="monthly income wanted")
    s.add_argument("--rate", type=float, default=1.0, help="local money for 1 unit of the target currency")
    s.add_argument("--price", type=float, nargs="*", default=[], help="monthly prices to compare, local money")
    s.add_argument("--mix", nargs="*", default=[], metavar="PRICE:CUSTOMERS")
    s.add_argument("--cost-share", type=float, default=0.0, help="share of revenue eaten by costs")
    s.add_argument("--cost-each", type=float, default=0.0, help="cost per customer per month (AI, messages, hosting)")
    s.add_argument("--churn", type=float, help="share of customers who leave each month")
    s.add_argument("--new", type=float, help="new paying customers per month")
    s.add_argument("--market", type=float, help="how many reachable customers exist")
    a = ap.parse_args(argv)
    assumed = {x.strip().replace("_", "-") for x in a.assumed.split(",") if x.strip()}
    known = {k.replace("_", "-") for k in vars(a)}
    if assumed - known:
        ap.error(f"--assumed names unknown inputs: {', '.join(sorted(assumed - known))}")
    inputs = {k: v for k, v in vars(a).items() if k not in ("cmd", "assumed", "json")}
    lines = []
    try:
        if a.cmd == "product":
            r = unit(**inputs); lines = show_unit(r, assumed)
        elif a.cmd == "goal":
            r = plan(**inputs); lines = show_unit(r["unit"], assumed)
            if not r["works"]:
                lines.append("This product loses money on every delivered order: more orders make it worse.")
            else:
                lines += ["", f"To earn {money(a.goal)} a month{star('goal', assumed)}",
                          f"  {r['orders_per_day']:.1f} orders a day, {r['shipped_per_day']:.1f} shipped, {r['delivered_per_month']:.0f} delivered a month",
                          f"  {money(r['ads_per_day'])} a day in ads (ad currency)",
                          f"  {money(r['capital_needed'])} of capital: {money(r['capital_in_goods'])} in goods, {money(r['capital_in_ads'])} in ads not yet paid back"]
                w = r.get("with_your_capital")
                if w and w["covers"] < 1:
                    lines.append(f"  Your {money(w['capital'])} covers {w['covers']:.0%}: {w['orders_per_day']:.1f} orders a day, {money(w['profit_per_month'])} a month")
                elif w:
                    lines.append(f"  Your {money(w['capital'])} is enough")
        else:
            mix = []
            for m in a.mix:
                p, _, c = m.partition(":")
                mix.append((float(p), int(c)))
            inputs["mix"], inputs["prices"] = mix, inputs.pop("price")
            r = saas(**inputs)
            lines = [f"Target: {money(r['target_local'])} a month{star('target', assumed)}{star('rate', assumed)}"]
            for row in r["rows"]:
                if row["customers"] is None:
                    lines.append(f"  at {money(row['price'])}: loses money on every customer"); continue
                t = f"  at {money(row['price'])}: {row['customers']} customers ({money(row['left_per_customer'])} left from each{star('cost-share', assumed) or star('cost-each', assumed)})"
                if "share_of_market" in row: t += f", {row['share_of_market']:.1%} of the market{star('market', assumed)}"
                if "leave_each_month" in row: t += f", {row['leave_each_month']:.0f} leave each month{star('churn', assumed)}"
                if "months" in row: t += f", {row['months']} months to get there" if row["months"] else ", never reached at this pace"
                lines.append(t)
            if "ceiling" in r and math.isfinite(r["ceiling"]):
                lines.append(f"  {a.new:g} new a month with {a.churn:.0%} leaving levels off at {r['ceiling']:.0f} customers")
            if "mix" in r:
                m = r["mix"]; lines.append(f"  mix: {m['customers']} customers, {money(m['revenue'])} revenue, {money(m['left_after_costs'])} left, {m['covers_target']:.0%} of the target")
    except (ValueError, ZeroDivisionError) as e:
        ap.error(str(e))
    if assumed:
        lines += ["", "* a guess: " + ", ".join(sorted(assumed)) + ". Replace with a real number before deciding."]
    if a.json:
        print(json.dumps({"inputs": inputs, "assumed": sorted(assumed), "result": r}, indent=2, default=str))
    else:
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
