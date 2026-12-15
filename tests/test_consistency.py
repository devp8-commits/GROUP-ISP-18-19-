"""Consistency checks on the two companies' inputs (spec #6, story 17).

Each check must run on its own: a forecast-length mismatch must not hide
the WACC-versus-growth flag for either company.
Run from the repo root: python -m unittest discover -s tests
"""
import unittest

from support import load_pair
from src.swap_ratio import consistency_checks


class ConsistencyCheckTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = load_pair()

    def test_company_b_wacc_below_growth_is_flagged_with_forecast_mismatch(self):
        b = dict(self.b, wacc=0.04, terminal_growth=0.05, fcf_forecast=self.b["fcf_forecast"][:3])
        issues = consistency_checks(self.a, b)
        self.assertIn("Beta Fabrics Ltd: WACC must be above terminal growth", issues)
        self.assertTrue(any("Forecast periods differ" in i for i in issues))

    def test_company_a_wacc_below_growth_is_flagged_with_forecast_mismatch(self):
        a = dict(self.a, wacc=0.04, terminal_growth=0.05)
        b = dict(self.b, fcf_forecast=self.b["fcf_forecast"][:3])
        issues = consistency_checks(a, b)
        self.assertIn("Alpha Textiles Ltd: WACC must be above terminal growth", issues)
        self.assertTrue(any("Forecast periods differ" in i for i in issues))

    def test_forecast_mismatch_is_reported_once(self):
        b = dict(self.b, fcf_forecast=self.b["fcf_forecast"][:3])
        issues = consistency_checks(self.a, b)
        self.assertEqual(sum("Forecast periods differ" in i for i in issues), 1)


if __name__ == "__main__":
    unittest.main()
