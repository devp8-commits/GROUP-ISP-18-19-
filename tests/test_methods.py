"""Valuation method formulas, checked against the FAC 112 chapter notes (docs/valuation-rules.md).

Independent sources: the notes' worked examples and hand-computed inputs, not the report output.
Run from the repo root: python -m unittest discover -s tests
"""
import unittest

import support  # noqa: F401  (puts the repo root on sys.path)
from src.swap_ratio import swap_ratio
from src.valuation import ccm, ecv, future_maintainable_profit, market_price, nav
from support import load_inputs

BASE_COMPANY = {
    "shares_outstanding_crore": 1.0, "market_price_vwap": 100.0, "ebitda": 100.0, "net_debt": 200.0,
    "realisable_assets": 1000.0, "external_liabilities": 300.0, "notional_calls": 0.0, "preference_capital": 50.0,
    "partly_paid_shares": 0.0,
    "pbt_history": [100.0], "pbt_adjustments": [], "future_recurring_expense": 0.0,
    "tax_rate": 0.0, "capitalisation_rate": 0.10,
}


def company(**changes):
    return dict(BASE_COMPANY, **changes)


class MarketAndCcmTests(unittest.TestCase):
    def test_market_price_is_the_vwap(self):
        self.assertEqual(market_price(company(market_price_vwap=420.0))[0], 420.0)

    def test_ccm_uses_median_ev_ebitda(self):
        peers = [{"peer": "x", "ev_ebitda": m} for m in (7.0, 8.0, 9.0)]  # median 8
        # (8 x 100 - 200) / 10 shares = 60
        self.assertAlmostEqual(ccm(company(shares_outstanding_crore=10.0), peers)[0], 60.0)


class NavTests(unittest.TestCase):
    def test_nav_is_assets_less_liabilities_plus_calls_less_preference(self):
        # (1000 - 300 - 50) / 10 shares = 65
        self.assertAlmostEqual(nav(company(shares_outstanding_crore=10.0))[0], 65.0)

    def test_notional_calls_are_added_then_unpaid_call_deducted(self):
        # (1000 - 300 + 20 - 50) / 10 shares = 67; less 20 / 10 partly paid shares = 2 -> 65
        c = company(shares_outstanding_crore=10.0, notional_calls=20.0, partly_paid_shares=10.0)
        self.assertAlmostEqual(nav(c)[0], 65.0)


class EcvTests(unittest.TestCase):
    def test_worked_example_capitalised_value_from_notes(self):
        # Notes section 4: PAT 10,30,464.17 at a 10% rate gives a capitalised value of 1,03,04,641.67
        c = company(pbt_history=[1030464.17], tax_rate=0.0, capitalisation_rate=0.10)
        self.assertAlmostEqual(ecv(c)[0], 10304641.67, delta=0.05)

    def test_tax_is_deducted_before_capitalising(self):
        # PBT 100, tax 30% -> PAT 70; capitalised at 10% -> 700
        c = company(pbt_history=[100.0], tax_rate=0.30)
        self.assertAlmostEqual(ecv(c)[0], 700.0)

    def test_future_recurring_expense_is_deducted(self):
        # PBT 100, recurring expense 10, no tax -> 90; capitalised at 10% -> 900
        c = company(pbt_history=[100.0], future_recurring_expense=10.0)
        self.assertAlmostEqual(ecv(c)[0], 900.0)

    def test_abnormal_loss_is_added_back_to_its_year(self):
        # Notes: abnormal loss is ADDED BACK to that year's PBT. Years 100, 100, 100 + 10 in year 3 -> average 103.33
        c = company(pbt_history=[100.0, 100.0, 100.0], pbt_adjustments=[{"year": 3, "amount": 10.0}])
        pat, average, adjusted = future_maintainable_profit(c)
        self.assertAlmostEqual(average, 310.0 / 3)
        self.assertEqual(adjusted, [100.0, 100.0, 110.0])

    def test_non_recurring_gain_is_deducted_from_its_year(self):
        c = company(pbt_history=[100.0, 100.0, 100.0], pbt_adjustments=[{"year": 1, "amount": -20.0}])
        self.assertAlmostEqual(future_maintainable_profit(c)[1], 280.0 / 3)


class WeightsAndRatioTests(unittest.TestCase):
    def test_asset_approach_has_nil_weight_in_every_set(self):
        _, weights = load_inputs()
        for name, ws in {"base": weights["base"], **weights["scenarios"]}.items():
            with self.subTest(weights=name):
                self.assertEqual(ws["nav"], 0.0)

    def test_every_weight_set_adds_to_one(self):
        _, weights = load_inputs()
        for name, ws in {"base": weights["base"], **weights["scenarios"]}.items():
            with self.subTest(weights=name):
                self.assertAlmostEqual(sum(ws.values()), 1.0)

    def test_exchange_ratio_is_transferor_value_over_transferee_value(self):
        # Notes section 5: Exchange Ratio = FV per share of transferor / FV per share of transferee.
        # swap_ratio(value_a, value_b) = value_b / value_a: shares of A per share of B.
        self.assertAlmostEqual(swap_ratio(100.0, 250.0), 2.5)


if __name__ == "__main__":
    unittest.main()
