"""Tests for the report's consistency, decisions and draft-header sections (ticket #9).

Seam: the report text returned by build_report.
Run from the repo root: python -m unittest discover -s tests
"""
import unittest

from support import load_pair, load_inputs, sample_report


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
        self.a, self.b = load_pair()
        self.peers, self.weights = load_inputs()

    def report(self, a=None, b=None):
        return sample_report(a or self.a, b or self.b)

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
        self.assertIn("Final share exchange ratio, sign-off, and board approval", body)

    def test_header_marks_report_as_draft_not_final_opinion(self):
        text = self.report()
        self.assertIn("Draft for review by a Registered Valuer; not a final opinion.", text.splitlines()[2])

    def test_header_names_valuation_date_and_currency(self):
        text = self.report()
        self.assertIn("Valuation date 2026-12-31. Values per share in INR.", text)


if __name__ == "__main__":
    unittest.main()
