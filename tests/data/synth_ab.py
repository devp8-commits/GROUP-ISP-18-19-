"""Synthetic pair for feature 002: SYNTH-ACQUIRER and SYNTH-TARGET. Not real data.

Values come from specs/002-swap-ratio/tests.md. Each function returns a fresh copy.
"""

from decimal import Decimal as D


def _alternating(low: str, high: str) -> list:
    """60 closing prices alternating low and high: the average is (low+high)/2."""
    return [D(low), D(high)] * 30


def acquirer() -> dict:
    return {
        "name": "SYNTH-ACQUIRER",
        "valuation_date": "2026-12-31",
        "currency": "INR",
        "share_count": D("5.0"),
        "net_profit": D("180.0"),
        "ebitda": D("320.0"),
        "net_debt": D("150.0"),
        "net_assets": D("1100.0"),
        "prices": _alternating("410", "430"),
        "fcf": [D("190"), D("210"), D("230"), D("250"), D("270")],
        "discount_rate": D("0.12"),
        "terminal_growth": D("0.05"),
        "source": "SYNTH-ACQUIRER synthetic financials and price series",
    }


def target() -> dict:
    return {
        "name": "SYNTH-TARGET",
        "valuation_date": "2026-12-31",
        "currency": "INR",
        "share_count": D("2.0"),
        "net_profit": D("50.0"),
        "ebitda": D("95.0"),
        "net_debt": D("40.0"),
        "net_assets": D("380.0"),
        "prices": _alternating("300", "320"),
        "fcf": [D("60"), D("65"), D("70"), D("75"), D("80")],
        "discount_rate": D("0.13"),
        "terminal_growth": D("0.05"),
        "source": "SYNTH-TARGET synthetic financials and price series",
    }


def peers() -> list:
    return [
        {"name": "SYNTH-PEER-1", "pe": D("14.5"), "ev_ebitda": D("8.2")},
        {"name": "SYNTH-PEER-2", "pe": D("12.0"), "ev_ebitda": D("7.5")},
        {"name": "SYNTH-PEER-3", "pe": D("16.8"), "ev_ebitda": D("9.1")},
        {"name": "SYNTH-PEER-4", "pe": D("11.2"), "ev_ebitda": D("6.9")},
        {"name": "SYNTH-PEER-5", "pe": D("13.6"), "ev_ebitda": D("7.8")},
    ]


def weights() -> dict:
    """Named scenarios: market, comparables, DCF, NAV. Each sums to 1."""
    return {
        "base": {"market": D("0.30"), "comparables": D("0.20"), "dcf": D("0.40"), "nav": D("0.10")},
        "equal": {"market": D("0.25"), "comparables": D("0.25"), "dcf": D("0.25"), "nav": D("0.25")},
        "market_heavy": {"market": D("0.50"), "comparables": D("0.20"), "dcf": D("0.20"), "nav": D("0.10")},
        "dcf_heavy": {"market": D("0.20"), "comparables": D("0.10"), "dcf": D("0.60"), "nav": D("0.10")},
    }
