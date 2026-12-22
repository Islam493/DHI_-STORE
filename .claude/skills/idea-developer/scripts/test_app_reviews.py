"""Run: python3 -m unittest discover -s scripts   (from the skill folder)"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import app_reviews as ar  # noqa: E402

ONE = """<div>{date}</div><div data-truncate-review><div data-truncate-content-copy class="x">{body}</div>
<button>Show more</button></div><span title="{store}">{store}</span>
<button data-review-share-link="/reviews/{n}" data-review-id="{n}" aria-label="Copy link"></button>
<div>{country}</div><div>{used}</div>"""


def page(*reviews):
    return "<main>" + "".join(ONE.format(**r) for r in reviews) + "</main>"


A = dict(date="May 3, 2026", body="<p>Did it all in Excel &amp; guessed half.</p>\n<p>Not anymore.</p>",
         store="Shop &amp; Co", n=11, country="Algeria", used="5 months using the app")
B = dict(date="June 9, 2026", body="", store="Second", n=22, country="Pakistan", used="1 day using the app")


class Reviews(unittest.TestCase):
    def test_reads_each_review_with_its_own_details(self):
        first, second = ar.parse(page(A, B))
        self.assertEqual(first, {
            "store": "Shop & Co", "country": "Algeria", "date": "May 3, 2026", "used": "5 months using the app",
            "text": "Did it all in Excel & guessed half. Not anymore.", "link": "https://apps.shopify.com/reviews/11"})
        self.assertEqual((second["store"], second["date"], second["country"], second["text"]),
                         ("Second", "June 9, 2026", "Pakistan", ""))

    def test_page_without_reviews(self):
        self.assertEqual(ar.parse("<main>No reviews yet</main>"), [])

    def test_filters(self):
        both = ar.parse(page(A, B))
        self.assertEqual([r["store"] for r in ar.keep(both, country="algeria")], ["Shop & Co"])
        self.assertEqual([r["store"] for r in ar.keep(both, grep=r"\bexcel\b")], ["Shop & Co"])
        self.assertEqual(ar.keep(both, country="Algeria", grep="courier"), [])


if __name__ == "__main__":
    unittest.main()
