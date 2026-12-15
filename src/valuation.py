"""Valuation methods. Every function returns a value per share and the steps used."""
import csv
from statistics import median


def load_peers(path):
    with open(path, newline="") as f:
        return [{"peer": r["peer"], "pe": float(r["pe"]), "ev_ebitda": float(r["ev_ebitda"])}
                for r in csv.DictReader(f)]


def market_price(c):
    v = c["avg_share_price_60d"]
    return v, f"60-day average share price = {v:.2f}"


def comparables(c, peers):
    pe = median(p["pe"] for p in peers)
    ev_mult = median(p["ev_ebitda"] for p in peers)
    shares = c["shares_outstanding_crore"]
    by_pe = pe * c["net_profit"] / shares
    by_ev = (ev_mult * c["ebitda"] - c["net_debt"]) / shares
    v = (by_pe + by_ev) / 2
    steps = (f"Median peer P/E {pe:.2f} x net profit {c['net_profit']} / {shares} cr shares = {by_pe:.2f}; "
             f"median EV/EBITDA {ev_mult:.2f} x EBITDA {c['ebitda']} - net debt {c['net_debt']}, "
             f"/ {shares} cr shares = {by_ev:.2f}; average = {v:.2f}")
    return v, steps


def dcf(c):
    w, g, fcf = c["wacc"], c["terminal_growth"], c["fcf_forecast"]
    pv = sum(f / (1 + w) ** (t + 1) for t, f in enumerate(fcf))
    tv = fcf[-1] * (1 + g) / (w - g)
    pv_tv = tv / (1 + w) ** len(fcf)
    equity = pv + pv_tv - c["net_debt"]
    v = equity / c["shares_outstanding_crore"]
    steps = (f"PV of {len(fcf)}-year FCF {pv:.2f} + PV of terminal value {pv_tv:.2f} "
             f"(WACC {w:.1%}, growth {g:.1%}) - net debt {c['net_debt']} = equity {equity:.2f} cr; "
             f"/ {c['shares_outstanding_crore']} cr shares = {v:.2f}")
    return v, steps


def nav(c):
    v = c["net_assets"] / c["shares_outstanding_crore"]
    return v, f"Net assets {c['net_assets']} / {c['shares_outstanding_crore']} cr shares = {v:.2f}"


def value_company(c, peers):
    return {
        "market": market_price(c),
        "comparables": comparables(c, peers),
        "dcf": dcf(c),
        "nav": nav(c),
    }
