"""AI fairness review (src/fairness_review.py)."""
import unittest

import support  # noqa: F401
from support import load_inputs, load_pair
from src.fairness_review import review, review_markdown
from src.weight_advisor import suggest_pair
from test_weight_advisor import hotel


def titles(rv, severity):
    return [f["title"] for f in rv["findings"] if f["severity"] == severity]


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = load_pair()
        self.peers, _ = load_inputs()

    def test_clean_case_is_fair(self):
        adv = suggest_pair(self.a, self.b, self.peers)
        rv = review(self.a, self.b, self.peers, adv["a"]["weights"], adv["b"]["weights"], adv)
        self.assertEqual(rv["verdict"], "Fair")
        self.assertEqual(titles(rv, "major") + titles(rv, "fail"), [])

    def test_issue_below_sebi_minimum_price_fails(self):
        h = hotel()
        weights_a = {"market": 0.0, "ccm": 0.0, "dcf": 0.0, "ecv": 0.0, "nav": 1.0}   # 220 < VWAP 420
        weights_b = {"market": 0.0, "ccm": 0.0, "dcf": 0.0, "ecv": 0.0, "nav": 1.0}
        rv = review(self.a, h, self.peers, weights_a, weights_b)
        self.assertEqual(rv["verdict"], "Not fair")
        self.assertIn("SEBI minimum issue price", titles(rv, "fail"))

    def test_net_assets_vs_market_price_is_flagged(self):
        h = hotel()
        adv = suggest_pair(self.a, h, [])
        rv = review(self.a, h, self.peers, adv["a"]["weights"], adv["b"]["weights"], adv)
        self.assertIn("Different bases of value", titles(rv, "major"))
        self.assertEqual(rv["verdict"], "Fair with reservations")
        self.assertTrue(any("discount" in q for q in rv["questions"]))

    def test_concentration_gives_sensitivity_range(self):
        h = hotel()
        nav_only = {"market": 0.0, "ccm": 0.0, "dcf": 0.0, "ecv": 0.0, "nav": 1.0}
        market_only = {"market": 1.0, "ccm": 0.0, "dcf": 0.0, "ecv": 0.0, "nav": 0.0}
        rv = review(self.a, h, self.peers, market_only, nav_only)
        f = [x for x in rv["findings"] if x["title"] == "Relies on one method: Hotel Co"][0]
        self.assertEqual(f["severity"], "major")
        self.assertIn("moves the ratio from", f["detail"])

    def test_inconsistent_valuation_dates_are_major(self):
        b = dict(self.b, valuation_date="2026-09-30")
        adv = suggest_pair(self.a, b, self.peers)
        rv = review(self.a, b, self.peers, adv["a"]["weights"], adv["b"]["weights"], adv)
        self.assertIn("Inconsistent assumptions", titles(rv, "major"))

    def test_markdown_is_labelled_as_ai_review(self):
        adv = suggest_pair(self.a, self.b, self.peers)
        rv = review(self.a, self.b, self.peers, adv["a"]["weights"], adv["b"]["weights"], adv)
        md = review_markdown(self.a, self.b, rv)
        self.assertIn("not the fairness opinion required from a SEBI-registered merchant banker", md)
        self.assertIn("**4. Conclusion.** Fair", md)


if __name__ == "__main__":
    unittest.main()
