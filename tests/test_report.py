"""Tests for the draft report, through build_report's returned text.

Run from the repo root: python -m unittest discover -s tests
"""
import re
import unittest

from support import sample_report

RANGE_LINE = re.compile(
    r"Range across weight scenarios: (\d+\.\d+) to (\d+\.\d+) shares .* "
    r"Recommended point \(base weights\): (\d+\.\d+)\."
)


def sensitivity_ratios(text):
    """Scenario name -> shares of A per 10 of B, read from the report's sensitivity table."""
    ratios, in_section = {}, False
    for line in text.splitlines():
        if line.startswith("## 4."):
            in_section = True
        elif line.startswith("## "):
            in_section = False
        elif in_section and line.startswith("| ") and not line.startswith("| Scenario"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            ratios[cells[0]] = float(cells[-1])
    return ratios


class RangeOfRatiosTests(unittest.TestCase):
    def setUp(self):
        self.text = sample_report()
        match = RANGE_LINE.search(self.text)
        self.assertIsNotNone(match, "report has no range line in the expected form")
        self.low, self.high, self.recommended = (float(g) for g in match.groups())
        self.table = sensitivity_ratios(self.text)

    def test_range_matches_lowest_and_highest_scenario_in_table(self):
        self.assertEqual(len(self.table), 4)
        self.assertAlmostEqual(self.low, min(self.table.values()), places=2)
        self.assertAlmostEqual(self.high, max(self.table.values()), places=2)

    def test_recommended_point_is_base_weight_row(self):
        self.assertAlmostEqual(self.recommended, self.table["base"], places=2)

    def test_recommended_point_lies_inside_range(self):
        self.assertLessEqual(self.low, self.recommended)
        self.assertLessEqual(self.recommended, self.high)

    def test_report_states_registered_valuer_chooses_final_ratio(self):
        self.assertIn("The Registered Valuer chooses the final ratio", self.text)

    def test_report_keeps_draft_disclaimer(self):
        self.assertIn("not a final opinion", self.text)


if __name__ == "__main__":
    unittest.main()
