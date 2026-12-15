"""Tests for the draft report, through build_report's returned text.

Run from the repo root: python -m unittest discover -s tests
"""
import json
import os
import sys
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.report import build_report  # noqa: E402
from src.valuation import load_peers  # noqa: E402


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


class RangeOfRatiosTests(unittest.TestCase):
    def setUp(self):
        a = load("company_a.json")
        b = load("company_b.json")
        peers = load_peers(os.path.join(ROOT, "data", "peers.csv"))
        self.text = build_report(a, b, peers, load("weights.json"), generated=date(2026, 12, 15))

    def line_with(self, phrase):
        matches = [line for line in self.text.splitlines() if phrase in line]
        self.assertTrue(matches, f"no line contains {phrase!r}")
        return matches[0]

    def test_range_shows_lowest_and_highest_scenario_ratio(self):
        # Scenario ratios per 10 shares of B: base 6.86, equal 7.11, market_heavy 7.11, dcf_heavy 6.65
        line = self.line_with("Range")
        self.assertIn("6.65", line)
        self.assertIn("7.11", line)

    def test_base_ratio_is_marked_as_recommended_inside_range(self):
        line = self.line_with("Recommended point")
        self.assertIn("6.86", line)
        low, high = 6.65, 7.11
        self.assertTrue(low <= 6.86 <= high)

    def test_report_states_registered_valuer_chooses_final_ratio(self):
        self.assertIn("The Registered Valuer chooses the final ratio", self.text)

    def test_report_keeps_draft_disclaimer(self):
        self.assertIn("not a final opinion", self.text)


if __name__ == "__main__":
    unittest.main()
