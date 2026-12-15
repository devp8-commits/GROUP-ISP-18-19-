"""SYNTH-A: a synthetic company for feature 001. Not real data.

Values come from specs/001-dcf-valuation/tests.md.
"""

from decimal import Decimal as D


def synth_a() -> dict:
    """Return a fresh copy of the SYNTH-A input (a new dict each call)."""
    return {
        "company_name": "SYNTH-A",
        "currency": "INR",
        "valuation_date": "2026-03-31",
        "free_cash_flow": [D("100"), D("110"), D("121"), D("133.10"), D("146.41")],
        "discount_rate": D("0.12"),
        "terminal_growth": D("0.05"),
        "net_debt": D("200"),
        "share_count": D("10"),
        "terminal_value_override": None,
        "sources": {
            "free cash flow": "SYNTH-A forecast, synthetic",
            "discount rate": "Input, synthetic",
            "terminal growth": "Input, synthetic",
            "net debt": "SYNTH-A balance sheet, synthetic",
            "share count": "SYNTH-A capital table, synthetic",
        },
    }
