"""FAC 112 gaps: face value in the ratio statement, partly paid NAV, thinly traded market price.

Expected values come from the notes' rules and hand-computed inputs, not from the report output.
"""
import unittest

import support  # noqa: F401  (puts the repo root on sys.path)
from src.swap_ratio import weighted_value
from src.valuation import market_price, nav
from support import load_pair, sample_report

BASE = {
    "shares_outstanding_crore": 1.0, "market_price_vwap": 100.0, "realisable_assets": 1000.0,
    "external_liabilities": 300.0, "notional_calls": 0.0, "preference_capital": 50.0,
    "partly_paid_shares": 0.0, "infrequently_traded": False,
}


def company(**changes):
    return dict(BASE, **changes)


class FaceValueTests(unittest.TestCase):
    def test_ratio_statement_carries_face_value_for_both_companies(self):
        text = sample_report()
        self.assertIn("equity shares of Alpha Textiles Ltd of ₹10 each fully paid up "
                      "for every 10 equity shares of Beta Fabrics Ltd of ₹10 each fully paid up", text)

    def test_face_value_comes_from_each_company(self):
        a, b = load_pair()
        text = sample_report(b=dict(b, face_value=2.0))
        self.assertIn("for every 10 equity shares of Beta Fabrics Ltd of ₹2 each fully paid up", text)


class PartlyPaidNavTests(unittest.TestCase):
    def test_fully_paid_company_has_no_deduction(self):
        # (1000 - 300 - 50) / 1 share = 650
        self.assertAlmostEqual(nav(company())[0], 650.0)

    def test_partly_paid_shares_deduct_unpaid_call_per_share(self):
        # Net assets (1000 - 300 + 20 - 50) = 670 over 1 share = 670; less unpaid 20 / 1 partly paid share = 650
        self.assertAlmostEqual(nav(company(notional_calls=20.0, partly_paid_shares=1.0))[0], 650.0)

    def test_unpaid_call_is_spread_over_partly_paid_shares_only(self):
        # Net assets (1000 - 300 + 20 - 50) = 670 over 10 shares = 67; less 20 / 5 partly paid = 4 -> 63
        c = company(shares_outstanding_crore=10.0, notional_calls=20.0, partly_paid_shares=5.0)
        self.assertAlmostEqual(nav(c)[0], 63.0)

    def test_notional_calls_without_partly_paid_shares_are_rejected(self):
        with self.assertRaises(ValueError):
            nav(company(notional_calls=20.0, partly_paid_shares=0.0))


class ThinlyTradedTests(unittest.TestCase):
    def test_thin_market_price_is_kept_in_background_only(self):
        value, steps = market_price(company(infrequently_traded=True, market_price_vwap=310.0))
        self.assertIsNone(value)
        self.assertIn("kept in background", steps)
        self.assertIn("CCM", steps)

    def test_traded_market_price_is_used(self):
        value, _ = market_price(company(market_price_vwap=310.0))
        self.assertEqual(value, 310.0)

    def test_thin_market_weight_moves_to_ccm(self):
        values = {"market": (None, ""), "ccm": (100.0, ""), "dcf": (200.0, ""),
                  "ecv": (300.0, ""), "nav": (400.0, "")}
        weights = {"market": 0.3, "ccm": 0.2, "dcf": 0.2, "ecv": 0.3, "nav": 0.0}
        # CCM takes market's 30%: 0.5 x 100 + 0.2 x 200 + 0.3 x 300 = 180
        self.assertAlmostEqual(weighted_value(values, weights), 180.0)

    def test_report_marks_thin_market_row_and_keeps_vwap_in_workings(self):
        a, _ = load_pair()
        text = sample_report(a=dict(a, infrequently_traded=True))
        self.assertIn("| Market price (VWAP) | 30% | n/a |", text)
        self.assertIn("kept in background only", text)


if __name__ == "__main__":
    unittest.main()
