"""Canonical terms in the report (spec #6, story 24 and the glossary).

'share exchange ratio' is the main term and 'Registered Valuer' names the signatory.
Run from the repo root: python -m unittest discover -s tests
"""
import re
import unittest

from support import sample_report


class CanonicalTermTests(unittest.TestCase):
    def setUp(self):
        self.text = sample_report()

    def test_recommended_section_uses_share_exchange_ratio(self):
        self.assertIn("## 3. Recommended share exchange ratio (base weights)", self.text)

    def test_decisions_section_uses_share_exchange_ratio(self):
        self.assertIn("- Final share exchange ratio, sign-off, and board approval", self.text)

    def test_report_does_not_use_swap_ratio_as_a_term(self):
        self.assertIsNone(re.search(r"swap ratio", self.text, flags=re.IGNORECASE))

    def test_header_names_registered_valuer(self):
        self.assertIn("Draft for review by a Registered Valuer; not a final opinion.", self.text)


if __name__ == "__main__":
    unittest.main()
