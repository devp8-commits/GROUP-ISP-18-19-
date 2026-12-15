"""Valuation methods, following the FAC 112 chapter notes (see docs/valuation-rules.md).

Each method returns (value per share in INR, workings text).
"""
import csv
from statistics import median


def load_peers(path):
    with open(path, newline="") as f:
        return [{"peer": r["peer"], "ev_ebitda": float(r["ev_ebitda"])} for r in csv.DictReader(f)]


def market_price(c):
    v = c["market_price_vwap"]
    return v, f"VWAP share price = {v:.2f}"


def ccm(c, peers):
    """Comparable companies multiple: median peer EV/EBITDA applied to the company's EBITDA."""
    mult = median(p["ev_ebitda"] for p in peers)
    shares = c["shares_outstanding_crore"]
    v = (mult * c["ebitda"] - c["net_debt"]) / shares
    return v, (f"Median peer EV/EBITDA {mult:.2f} x EBITDA {c['ebitda']} - net debt {c['net_debt']}, "
               f"/ {shares} cr shares = {v:.2f}")


def future_maintainable_profit(c):
    """Average normalised PBT, less future recurring expenses, less tax (PAT / FMP)."""
    adjusted = list(c["pbt_history"])
    for adj in c.get("pbt_adjustments", []):
        adjusted[adj["year"] - 1] += adj["amount"]
    average_pbt = sum(adjusted) / len(adjusted)
    before_tax = average_pbt - c["future_recurring_expense"]
    return before_tax * (1 - c["tax_rate"]), average_pbt, adjusted


def ecv(c):
    """Earnings capitalisation value: FMP x 100 / capitalisation rate, per share."""
    pat, average_pbt, adjusted = future_maintainable_profit(c)
    capitalised = pat / c["capitalisation_rate"]
    shares = c["shares_outstanding_crore"]
    v = capitalised / shares
    return v, (f"Normalised PBT {adjusted} (average {average_pbt:.2f}) - future recurring expense "
               f"{c['future_recurring_expense']}, less tax {c['tax_rate']:.0%} = FMP {pat:.2f} cr; "
               f"capitalised at {c['capitalisation_rate']:.0%} = {capitalised:.2f} cr; / {shares} cr shares = {v:.2f}")


def dcf(c):
    w, g, fcf = c["wacc"], c["terminal_growth"], c["fcf_forecast"]
    pv = sum(f / (1 + w) ** (t + 1) for t, f in enumerate(fcf))
    tv = fcf[-1] * (1 + g) / (w - g)
    pv_tv = tv / (1 + w) ** len(fcf)
    equity = pv + pv_tv - c["net_debt"]
    v = equity / c["shares_outstanding_crore"]
    return v, (f"PV of {len(fcf)}-year FCF {pv:.2f} + PV of terminal value {pv_tv:.2f} "
               f"(WACC {w:.1%}, growth {g:.1%}) - net debt {c['net_debt']} = equity {equity:.2f} cr; "
               f"/ {c['shares_outstanding_crore']} cr shares = {v:.2f}")


def nav(c):
    """Net asset value: realisable assets - external liabilities + notional calls - preference capital."""
    net = c["realisable_assets"] - c["external_liabilities"] + c["notional_calls"] - c["preference_capital"]
    shares = c["shares_outstanding_crore"]
    v = net / shares
    return v, (f"Realisable assets {c['realisable_assets']} - external liabilities {c['external_liabilities']} "
               f"+ notional calls {c['notional_calls']} - preference capital {c['preference_capital']} "
               f"= {net:.2f} cr; / {shares} cr shares = {v:.2f}")


def value_company(c, peers):
    return {
        "market": market_price(c),
        "ccm": ccm(c, peers),
        "dcf": dcf(c),
        "ecv": ecv(c),
        "nav": nav(c),
    }
