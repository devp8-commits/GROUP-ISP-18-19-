"""Tests for the starter valuation methods and swap-ratio logic.

Run from the repo root: python -m unittest discover -s tests
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.valuation import load_peers, market_price, comparables, dcf, nav, value_company  # noqa: E402
from src.swap_ratio import weighted_value, swap_ratio, consistency_checks  # noqa: E402


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


class ValuationMethodTests(unittest.TestCase):
    def setUp(self):
        self.a = load("company_a.json")
        self.b = load("company_b.json")
        self.peers = load_peers(os.path.join(ROOT, "data", "peers.csv"))

    def test_market_price_uses_60_day_average(self):
        value, _ = market_price(self.a)
        self.assertEqual(value, 420.0)

    def test_nav_divides_net_assets_by_shares(self):
        value, _ = nav(self.a)
        self.assertAlmostEqual(value, 1100.0 / 5.0)

    def test_comparables_median_of_peers(self):
        # Medians: P/E 13.6, EV/EBITDA 7.8 (see data/peers.csv)
        value, _ = comparables(self.a, self.peers)
        by_pe = 13.6 * 180.0 / 5.0
        by_ev = (7.8 * 320.0 - 150.0) / 5.0
        self.assertAlmostEqual(value, (by_pe + by_ev) / 2)

    def test_dcf_matches_reference_value(self):
        # Reference value from reports/swap_ratio_report.md
        value, _ = dcf(self.a)
        self.assertAlmostEqual(value, 592.19, places=2)

    def test_value_company_returns_all_four_methods(self):
        result = value_company(self.a, self.peers)
        self.assertEqual(set(result), {"market", "comparables", "dcf", "nav"})
        for value, steps in result.values():
            self.assertIsInstance(value, float)
            self.assertTrue(steps)


class SwapRatioTests(unittest.TestCase):
    def setUp(self):
        self.a = load("company_a.json")
        self.b = load("company_b.json")
        self.peers = load_peers(os.path.join(ROOT, "data", "peers.csv"))
        self.weights = load("weights.json")

    def test_weighted_value_base_weights_match_report(self):
        values = value_company(self.a, self.peers)
        self.assertAlmostEqual(weighted_value(values, self.weights["base"]), 480.75, places=2)

    def test_weights_must_sum_to_one(self):
        values = value_company(self.a, self.peers)
        with self.assertRaises(ValueError):
            weighted_value(values, {"market": 0.5, "comparables": 0.5, "dcf": 0.5, "nav": 0.5})

    def test_swap_ratio_is_value_b_over_value_a(self):
        self.assertAlmostEqual(swap_ratio(480.75, 329.76), 329.76 / 480.75)

    def test_sample_companies_give_report_ratio(self):
        values_a = value_company(self.a, self.peers)
        values_b = value_company(self.b, self.peers)
        ratio = swap_ratio(weighted_value(values_a, self.weights["base"]),
                           weighted_value(values_b, self.weights["base"]))
        self.assertAlmostEqual(ratio * 10, 6.86, places=2)


class ConsistencyCheckTests(unittest.TestCase):
    def setUp(self):
        self.a = load("company_a.json")
        self.b = load("company_b.json")

    def test_sample_companies_have_no_issues(self):
        self.assertEqual(consistency_checks(self.a, self.b), [])

    def test_wacc_gap_over_three_points_is_flagged(self):
        b = dict(self.b, wacc=self.a["wacc"] + 0.05)
        issues = consistency_checks(self.a, b)
        self.assertTrue(any("WACC gap" in i for i in issues))

    def test_wacc_must_exceed_terminal_growth(self):
        b = dict(self.b, wacc=0.04, terminal_growth=0.05)
        issues = consistency_checks(self.a, b)
        self.assertTrue(any("WACC must be above terminal growth" in i for i in issues))

    def test_different_forecast_length_is_flagged(self):
        b = dict(self.b, fcf_forecast=self.b["fcf_forecast"][:3])
        issues = consistency_checks(self.a, b)
        self.assertTrue(any("Forecast periods differ" in i for i in issues))


if __name__ == "__main__":
    unittest.main()
