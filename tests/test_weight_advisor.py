"""Weight suggestions with reasons (src/weight_advisor.py)."""
import unittest

import support  # noqa: F401
from support import load_inputs, load_pair
from src.weight_advisor import METHODS, suggest, suggest_pair


def hotel(**kw):
    """An unlisted, asset-heavy company with a short and volatile record and no forecast."""
    _, b = load_pair()
    b = dict(b, name="Hotel Co", listed=False, fixed_assets=17.8, total_assets=21.4, years_of_history=2,
             pbt_history=[0.79, 4.86, 1.30], pbt_adjustments=[], fcf_forecast=[], ebitda=2.6, net_debt=1.2,
             realisable_assets=106.5, external_liabilities=2.9, shares_outstanding_crore=1.2,
             property_fair_valued=True, future_recurring_expense=0)
    b.pop("market_price_vwap", None)
    b.update(kw)
    return b


class AdvisorTests(unittest.TestCase):
    def test_weights_add_to_100_in_steps_of_5(self):
        a, b = load_pair()
        peers, _ = load_inputs()
        for adv in suggest_pair(a, b, peers).values():
            self.assertAlmostEqual(sum(adv["weights"].values()), 1.0)
            for w in adv["weights"].values():
                self.assertAlmostEqual(w * 20, round(w * 20))

    def test_every_method_has_a_reason(self):
        a, b = load_pair()
        peers, _ = load_inputs()
        adv = suggest(a, peers)
        self.assertEqual(set(adv["reasons"]), set(METHODS))
        self.assertTrue(all(r.startswith(("Adopted", "Not adopted")) for r in adv["reasons"].values()))

    def test_listed_profitable_company_gets_market_and_earnings_methods(self):
        a, _ = load_pair()
        peers, _ = load_inputs()
        w = suggest(a, peers)["weights"]
        self.assertGreater(w["market"], 0)
        self.assertGreater(w["ccm"], 0)
        self.assertEqual(w["nav"], 0)

    def test_unlisted_asset_heavy_company_leans_on_net_assets(self):
        adv = suggest(hotel(), peers=[])
        w = adv["weights"]
        self.assertEqual(w["market"], 0)
        self.assertEqual(w["ccm"], 0)
        self.assertEqual(w["dcf"], 0)
        self.assertGreaterEqual(w["nav"], 0.7)
        self.assertIn("asset-heavy (fixed assets are 83% of total assets)", adv["reasons"]["nav"])
        self.assertIn("not listed", adv["reasons"]["market"])
        self.assertIn("forecast", adv["reasons"]["dcf"])

    def test_listed_issuer_to_unlisted_company_uses_sebi_minimum_price(self):
        a, _ = load_pair()
        peers, _ = load_inputs()
        adv = suggest(a, peers, counterpart=hotel(), issuer=True)
        self.assertEqual(adv["weights"]["market"], 1.0)
        self.assertEqual(adv["override"], "sebi_icdr_164")
        self.assertIn("regulation 164", adv["reasons"]["market"])

    def test_infrequently_traded_share_gets_no_market_weight(self):
        a, _ = load_pair()
        peers, _ = load_inputs()
        adv = suggest(dict(a, infrequently_traded=True), peers)
        self.assertEqual(adv["weights"]["market"], 0)
        self.assertIn("infrequently traded", adv["reasons"]["market"])

    def test_says_what_would_change_and_lowers_confidence_when_data_missing(self):
        a, _ = load_pair()
        adv = suggest(dict(a, fcf_forecast=[]), peers=[])
        joined = " ".join(adv["would_change"])
        self.assertIn("forecasts", joined)
        self.assertIn("peers", joined)
        self.assertIn(adv["confidence"], ("Low", "Medium"))


if __name__ == "__main__":
    unittest.main()
