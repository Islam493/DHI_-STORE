"""Run: python3 -m unittest discover -s scripts   (from the skill folder)"""
import contextlib
import io
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_economics as ue  # noqa: E402

ORDER = dict(price=4900, cost=2300, conf=.62, deliv=.78, cpa=1.2, rate=254, pack=150, ret=400)


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ue.main([str(a) for a in args])
    return out.getvalue()


class Product(unittest.TestCase):
    def test_by_hand(self):
        # 100 parcels shipped: 78 delivered, 22 refused, 100/.62 orders bought at 1.2 x 254
        kept = 78 * (4900 - 2300) - 100 * 150 - 22 * 400 - 100 / .62 * 1.2 * 254
        self.assertAlmostEqual(ue.unit(**ORDER)["profit"], kept / 78, places=6)

    def test_break_even_cost_is_really_break_even(self):
        top = ue.unit(**ORDER)["max_cost_per_order"]
        self.assertAlmostEqual(ue.unit(**{**ORDER, "cpa": top})["profit"], 0, places=6)

    def test_percent_typed_as_62_is_refused(self):
        with self.assertRaises(ValueError):
            ue.unit(**{**ORDER, "conf": 62})


class Goal(unittest.TestCase):
    PLAN = dict(ORDER, goal=270000, fixed=45000, capital=400000, lead=5, cover=10, payout=7)

    def test_running_the_plan_gives_the_goal_back(self):
        r = ue.plan(**self.PLAN)
        earned = r["orders_per_day"] * 30 * .62 * .78 * r["unit"]["profit"] - 45000
        self.assertAlmostEqual(earned, 270000, places=4)

    def test_smaller_capital_scales_down(self):
        r = ue.plan(**self.PLAN)["with_your_capital"]
        self.assertAlmostEqual(r["covers"], 400000 / 508732.17, places=4)
        self.assertLess(r["profit_per_month"], 270000)

    def test_losing_product_never_gets_a_plan(self):
        self.assertFalse(ue.plan(**{**self.PLAN, "price": 2500})["works"])


class Saas(unittest.TestCase):
    def test_customers(self):
        r = ue.saas(3000, [4900, 9900], rate=254)
        self.assertEqual([x["customers"] for x in r["rows"]], [156, 77])
        r = ue.saas(3000, [4900, 9900], rate=254, cost_share=.25)
        self.assertEqual([x["customers"] for x in r["rows"]], [208, 103])

    def test_exact_division_does_not_add_a_customer(self):
        self.assertEqual(ue.customers_needed(1000, 100), 10)

    def test_cost_above_price(self):
        self.assertIsNone(ue.customers_needed(1000, 100, cost_each=120))

    def test_churn_ceiling_matches_month_by_month_count(self):
        n, months = 0.0, 0
        while n < 100:
            n, months = n * .92 + 12, months + 1
        self.assertEqual(ue.months_to(100, 12, .08), months)
        self.assertIsNone(ue.months_to(200, 12, .08))
        self.assertAlmostEqual(ue.ceiling(12, .08), 150)
        self.assertEqual(ue.ceiling(12, 0), math.inf)

    def test_mix(self):
        m = ue.saas(3000, rate=254, mix=[(4900, 61), (9900, 35), (19900, 6)])["mix"]
        self.assertEqual((m["customers"], m["revenue"]), (102, 764800))


class CommandLine(unittest.TestCase):
    def test_guesses_are_marked(self):
        t = run("saas", "--target", 3000, "--rate", 254, "--price", 9900, "--cost-share", .25, "--assumed", "cost-share")
        self.assertIn("103 customers", t); self.assertIn("* a guess: cost-share", t)

    def test_json(self):
        args = ["product"] + [x for k, v in ORDER.items() for x in (f"--{k}", v)] + ["--json"]
        self.assertAlmostEqual(json.loads(run(*args))["result"]["profit"], 1664.6, places=1)

    def test_unknown_guess_is_an_error(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            run("saas", "--target", 3000, "--price", 9900, "--assumed", "luck")


if __name__ == "__main__":
    unittest.main()
