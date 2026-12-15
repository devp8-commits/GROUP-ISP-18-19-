"""Tests for build_report against the committed draft report (ticket #10).

Seam: the report text returned by build_report.
Run from the repo root: python -m unittest discover -s tests
"""
import json
import os
import re
import sys
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.report import build_report  # noqa: E402
from src.valuation import load_peers  # noqa: E402

BASE_RATIO_LINE = (
    "**6.86 equity shares of Alpha Textiles Ltd for every 10 equity shares of Beta Fabrics Ltd**"
)
RANGE_LINE = "Range across weight scenarios: 6.65 to 7.11 shares of Alpha Textiles Ltd per 10 of Beta Fabrics Ltd."
RECOMMENDED_LINE = "Recommended point (base weights): 6.86."


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


class CommittedDraftTests(unittest.TestCase):
    def setUp(self):
        a = load("company_a.json")
        b = load("company_b.json")
        peers = load_peers(os.path.join(ROOT, "data", "peers.csv"))
        self.text = build_report(a, b, peers, load("weights.json"), generated=date(2026, 12, 15))
        with open(os.path.join(ROOT, "reports", "swap_ratio_report.md")) as f:
            self.committed = f.read()

    def test_report_matches_committed_draft_exactly(self):
        self.assertEqual(self.text, self.committed)

    def test_base_ratio_matches_committed_draft(self):
        self.assertIn(BASE_RATIO_LINE, self.text)
        self.assertIn(BASE_RATIO_LINE, self.committed)

    def test_range_and_recommended_point_appear(self):
        self.assertIn(RANGE_LINE, self.text)
        self.assertIn(RECOMMENDED_LINE, self.text)

    def test_each_report_section_appears_in_order(self):
        headings = re.findall(r"^## (\d)\. ", self.text, flags=re.M)
        self.assertEqual(headings, ["1", "2", "3", "4", "5", "6"])


if __name__ == "__main__":
    unittest.main()
