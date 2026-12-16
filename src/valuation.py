"""Valuation methods, following the FAC 112 chapter notes (see docs/valuation-rules.md).

Each method returns (value per share in INR, workings text).
"""
import csv
from statistics import median


def load_peers(path):
    with open(path, newline="") as f:
        return [{"peer": r["peer"], "ev_ebitda": float(r["ev_ebitda"])} for r in csv.DictReader(f)]


def market_price(c):
    """VWAP share price. For an infrequently traded listed share the price is kept in the background
    only (value None) and the weights move to CCM (see swap_ratio.weighted_value)."""
    if not c.get("listed", True):
        return None, "Not listed: no market price"
    v = c["market_price_vwap"]
    if c.get("infrequently_traded"):
        return None, (f"VWAP {v:.2f} kept in background only: infrequently traded, so CCM is applied instead")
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
    w, g, fcf = c["wacc"], c["terminal_growth"], c.get("fcf_forecast") or []
    if not fcf:
        return None, "No cash flow forecast provided: DCF not computed"
    pv = sum(f / (1 + w) ** (t + 1) for t, f in enumerate(fcf))
    tv = fcf[-1] * (1 + g) / (w - g)
    pv_tv = tv / (1 + w) ** len(fcf)
    equity = pv + pv_tv - c["net_debt"]
    v = equity / c["shares_outstanding_crore"]
    return v, (f"PV of {len(fcf)}-year FCF {pv:.2f} + PV of terminal value {pv_tv:.2f} "
               f"(WACC {w:.1%}, growth {g:.1%}) - net debt {c['net_debt']} = equity {equity:.2f} cr; "
               f"/ {c['shares_outstanding_crore']} cr shares = {v:.2f}")


def nav(c):
    """Net asset value per share, following the notes (section 3).

    Net assets = realisable assets - external liabilities + notional calls - preference capital.
    Fully paid value per share = net assets / total shares.
    Partly paid shares: less the unpaid call per partly paid share (notional calls / partly paid shares).
    """
    calls, partly = c["notional_calls"], c["partly_paid_shares"]
    if calls and not partly:
        raise ValueError("Notional calls given but no partly paid shares to spread them over")
    net = c["realisable_assets"] - c["external_liabilities"] + calls - c["preference_capital"]
    shares = c["shares_outstanding_crore"]
    fully_paid = net / shares
    unpaid = calls / partly if partly else 0.0
    v = fully_paid - unpaid
    head = (f"Realisable assets {c['realisable_assets']} - external liabilities {c['external_liabilities']} "
            f"+ notional calls {calls} - preference capital {c['preference_capital']} = {net:.2f} cr; "
            f"/ {shares} cr shares")
    if partly:
        return v, (f"{head} = fully paid {fully_paid:.2f}; less unpaid call per partly paid share "
                   f"{unpaid:.2f} ({calls} / {partly} cr partly paid) = {v:.2f}")
    return v, f"{head} = {v:.2f}"


def value_company(c, peers):
    return {
        "market": market_price(c),
        "ccm": ccm(c, peers),
        "dcf": dcf(c),
        "ecv": ecv(c),
        "nav": nav(c),
    }
