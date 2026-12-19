"""Tests for build_report against the committed draft report (ticket #10).

Seam: the report text returned by build_report.
Run from the repo root: python -m unittest discover -s tests
"""
import os
import re
import unittest

from support import sample_report

BASE_RATIO_LINE = (
    "**6.67 equity shares of Alpha Textiles Ltd of ₹10 each fully paid up for every 10 equity shares of Beta Fabrics Ltd of ₹10 each fully paid up**"
)
RANGE_LINE = "Range across weight scenarios: 6.48 to 6.95 shares of Alpha Textiles Ltd per 10 of Beta Fabrics Ltd."
RECOMMENDED_LINE = "Recommended point (base weights): 6.67."


class CommittedDraftTests(unittest.TestCase):
    def setUp(self):
        self.text = sample_report()
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "swap_ratio_report.md")) as f:
            self.committed = f.read()

    def test_report_matches_committed_draft_exactly(self):
        # Ignore the "Generated <date>" stamp: running main.py rewrites it with today's date.
        stamp = re.compile(r"Generated \d{4}-\d{2}-\d{2} ")
        self.assertEqual(stamp.sub("Generated <date> ", self.text), stamp.sub("Generated <date> ", self.committed))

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
