"""The draft in the registered valuer format (src/valuer_report.py)."""
import re
import unittest

import support  # noqa: F401
from support import REPORT_DATE, load_inputs, load_pair
from src.valuer_report import build_valuer_report, simple_ratio

FULL_ENGAGEMENT = {"valuer_name": "R. Valuer", "valuer_reg_no": "IBBI/RV/00/0000/00000",
                   "appointing_authority": "Boards of both companies", "appointment_date": "2026-11-20",
                   "other_experts": "None", "interest_disclosure": "No interest or conflict",
                   "inspections": "Management discussions"}


def report(**kw):
    a, b = load_pair()
    peers, weights = load_inputs()
    for k in ("a", "b"):
        if k in kw:
            (a if k == "a" else b).update(kw.pop(k))
    return build_valuer_report(a, b, peers, weights, generated=REPORT_DATE, **kw)


class StructureTests(unittest.TestCase):
    def test_sections_in_valuer_order(self):
        heads = re.findall(r"^## (.+)$", report(), flags=re.M)
        self.assertEqual(heads[:10], [
            "1. Background, purpose and scope", "2. Share capital", "3. Sources of information",
            "4. Procedures adopted and valuation standards", "5. Valuation approach and methodology",
            "6. Major factors that influenced the valuation", "7. Computation of fair share exchange ratio",
            "8. Recommendation", "9. Restrictions on use", "10. Caveats, limitations and disclaimers"])

    def test_computation_table_has_exchange_format_rows(self):
        text = report()
        for row in ("| Market approach |", "| Income approach |", "| Asset approach |",
                    "| **Relative value per share** |", "| **Exchange ratio (rounded off)** |"):
            self.assertIn(row, text)
        self.assertIn("**468.48**", text)
        self.assertIn("**312.70**", text)

    def test_recommendation_uses_real_practice_1000_format_with_face_values(self):
        self.assertIn("**1000 (One thousand) equity shares of Alpha Textiles Ltd of ₹10 each fully paid up for every "
                      "1498 (One thousand four hundred and ninety-eight) equity shares of Beta Fabrics Ltd of ₹10 each "
                      "fully paid up.**", report())

    def test_simple_ratio_style_still_available(self):
        self.assertIn("**2 (Two) equity shares of Alpha Textiles Ltd of ₹10 each fully paid up for every "
                      "3 (Three) equity shares of Beta Fabrics Ltd of ₹10 each fully paid up.**",
                      report(ratio_style="simple"))

    def test_per_company_weights_advice_and_review_annexures(self):
        from src.weight_advisor import suggest_pair
        from src.fairness_review import review
        a, b = load_pair()
        peers, weights = load_inputs()
        adv = suggest_pair(a, b, peers)
        cw = {"a": adv["a"]["weights"], "b": adv["b"]["weights"]}
        rv = review(a, b, peers, cw["a"], cw["b"], adv)
        text = build_valuer_report(a, b, peers, weights, generated=REPORT_DATE, company_weights=cw,
                                   advice=adv, review=rv)
        self.assertIn("## Annexure 5: AI weight suggestions", text)
        self.assertIn("## Annexure 6: AI fairness review", text)
        self.assertIn("It is not the fairness opinion required from a SEBI-registered merchant banker.", text)
        self.assertIn("| used (per company) |", text)
        self.assertIn("Alpha Textiles Ltd: Adopted (30%, strong basis)", text)

    def test_nil_weight_method_gets_a_reason(self):
        self.assertIn("Not adopted (nil weight). The companies are valued as going concerns", report())

    def test_unexplained_nil_weight_asks_valuer_for_reason(self):
        a, b = load_pair()
        peers, weights = load_inputs()
        weights = dict(weights, base={"market": 0.5, "ccm": 0.0, "dcf": 0.2, "ecv": 0.3, "nav": 0.0})
        text = build_valuer_report(a, b, peers, weights, generated=REPORT_DATE)
        self.assertIn("Comparable companies method (EV/EBITDA).* Not adopted (nil weight). [TO COMPLETE]", text)

    def test_infrequently_traded_share_explained(self):
        text = report(b={"infrequently_traded": True})
        self.assertIn("Not adopted for Beta Fabrics Ltd: shares infrequently traded", text)

    def test_does_not_use_swap_ratio_as_a_term(self):
        self.assertIsNone(re.search(r"swap ratio", report().split("*Generated")[0], flags=re.I))


class Rule8Tests(unittest.TestCase):
    def test_draft_marks_missing_items_to_complete(self):
        text = report()
        self.assertIn("**DRAFT for review by a Registered Valuer; not a final opinion.**", text)
        self.assertIn("| (d) Disclosure of valuer interest or conflict | Section 1.7 | To complete |", text)

    def test_all_twelve_items_covered_when_details_given(self):
        text = report(engagement=FULL_ENGAGEMENT, a={"business_description": "Yarn."},
                      b={"business_description": "Fabric."})
        self.assertEqual(text.count("| Covered |"), 12)
        self.assertNotIn("[TO COMPLETE]", text)

    def test_signed_report_uses_valuer_final_ratio(self):
        approvals = {"gate1": {"by": "R. Valuer", "at": "2026-12-16 10:00", "weights_changed": False},
                     "gate2": {"by": "R. Valuer", "reg_no": "IBBI/RV/00/0000/00000", "at": "2026-12-16 11:00",
                               "final_n": 67, "final_d": 100}}
        text = report(engagement=FULL_ENGAGEMENT, approvals=approvals)
        self.assertIn("**Signed off by R. Valuer", text)
        self.assertIn("67 (Sixty-seven) equity shares", text)
        self.assertNotIn("DRAFT", text)


class SimpleRatioTests(unittest.TestCase):
    def test_smallest_whole_number_ratio_within_tolerance(self):
        self.assertEqual(simple_ratio(0.6675), (2, 3))
        self.assertEqual(simple_ratio(1.0), (1, 1))

    def test_per_1000_format(self):
        from src.valuer_report import ratio_per_1000
        self.assertEqual(ratio_per_1000(86.33 / 576.95), (1000, 6683))
        self.assertEqual(ratio_per_1000(2.5), (2500, 1000))
        self.assertEqual(simple_ratio(0.1087), (5, 46))

    def test_result_within_quarter_percent(self):
        for r in (0.3141, 1.2345, 2.718, 0.0123):
            n, d = simple_ratio(r)
            self.assertLessEqual(abs(n / d - r) / r, 0.0025)


if __name__ == "__main__":
    unittest.main()
