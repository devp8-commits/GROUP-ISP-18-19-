"""Tests for the report's consistency, decisions and draft-header sections (ticket #9).

Seam: the report text returned by build_report.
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


def section(text, number):
    """Return the lines of the report section starting with '## <number>.'"""
    lines, inside = [], False
    for line in text.splitlines():
        if line.startswith(f"## {number}."):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside:
            lines.append(line)
    return "\n".join(lines)


class ReportSectionTests(unittest.TestCase):
    def setUp(self):
        self.a = load("company_a.json")
        self.b = load("company_b.json")
        self.peers = load_peers(os.path.join(ROOT, "data", "peers.csv"))
        self.weights = load("weights.json")

    def report(self, a=None, b=None):
        return build_report(a or self.a, b or self.b, self.peers, self.weights,
                            generated=date(2026, 12, 15))

    def test_consistency_section_says_no_issues_for_matching_inputs(self):
        self.assertIn("No issues found.", section(self.report(), 1))

    def test_consistency_section_lists_each_issue_found(self):
        b = dict(self.b, wacc=self.a["wacc"] + 0.05)
        body = section(self.report(b=b), 1)
        self.assertIn("WACC gap above 3 points", body)
        self.assertNotIn("No issues found.", body)

    def test_decisions_section_names_weights_assumptions_ratio_and_sign_off(self):
        body = section(self.report(), 6)
        self.assertIn("Final method weights and key assumptions", body)
        self.assertIn("Final swap ratio, sign-off, and board approval", body)

    def test_header_marks_report_as_draft_not_final_opinion(self):
        text = self.report()
        self.assertIn("Draft for review by a registered valuer; not a final opinion.", text.splitlines()[2])

    def test_header_names_valuation_date_and_currency(self):
        text = self.report()
        self.assertIn("Valuation date 2026-12-31. Values per share in INR.", text)


if __name__ == "__main__":
    unittest.main()
