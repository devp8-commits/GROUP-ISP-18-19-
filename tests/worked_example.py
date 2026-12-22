"""Recalculates one whole FinValue case (Waaree Energies into Adani Power) without using any of the website's code.

It follows CALCULATION_RULES.md from the raw daily prices and filed figures in tests/worked-example.json.
tests/run-worked-example-test.js runs the website's own functions on the same inputs and checks that both agree.
Run: python3 tests/worked_example.py          (prints the workings)
     python3 tests/worked_example.py --json   (prints the results only)
"""
import json, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
METHODS = ["MP", "CCM", "DCF", "ECV", "NAV"]


def r2(x):
    """Round half up to 2 decimals, as the website does (13.005 -> 13.01)."""
    return math.floor(x * 100 + .5 + 1e-9) / 100


def vwap(rows):
    return sum(r[3] for r in rows) / sum(r[2] for r in rows)          # turnover / volume


def quantile(v, q):
    v = sorted(v); i = (len(v) - 1) * q; lo = int(i); hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


def peer_multiple(peers):
    m = {}
    for p in peers:
        ev = p["close"] * p["shares_cr"] + p["borrowings_cr"] + p["minority_interest_cr"] - p["cash_cr"]
        if p["ebitda_cr"] > 0 and ev > 0:
            m[p["company"]] = r2(ev / p["ebitda_cr"])
    keep = dict(m)
    if len(m) >= 5:
        q1, q3 = quantile(m.values(), .25), quantile(m.values(), .75)
        keep = {k: v for k, v in m.items() if q1 - 1.5 * (q3 - q1) <= v <= q3 + 1.5 * (q3 - q1)}
    return r2(statistics.median(keep.values())), keep, [k for k in m if k not in keep]


def value(c, a):
    f, w = c["figures"], {}
    ke, g, gt, tax = (a[k] / 100 for k in ("capitalisation_rate_pct", "growth_pct", "long_term_growth_pct", "tax_pct"))
    sh, op = f["shares"], f["pbt"] - f["exc"]                          # operating profit before tax, without one-offs
    w["v90"], w["v10"] = vwap(c["prices"][:90]), vwap(c["prices"][:10])
    v = {"MP": r2(max(w["v90"], w["v10"]))}
    w["market_cap"] = v["MP"] * sh
    w["ebitda"] = op + f["fin"] + f["dep"] - f["oi"]
    w["multiple"], w["peers"], w["outliers"] = peer_multiple(c["peers"])
    v["CCM"] = r2((w["ebitda"] * w["multiple"] - f["debt"] + f["cash"]) / sh)
    # DCF
    w["ebit"] = op + f["fin"]; w["nopat"] = w["ebit"] * (1 - tax)
    w["roic"] = w["nopat"] / (f["equity"] + f["debt"] - f["cash"])
    w["kd"] = min(.14, max(.06, f["fin"] / f["debt"])) if f["debt"] > 0 and f["fin"] > 0 else .09
    e = v["MP"] * sh
    w["wacc"] = (ke * e + w["kd"] * (1 - tax) * f["debt"]) / (e + f["debt"])
    w["ronic"] = max(w["roic"], w["wacc"])
    keep = lambda x: 1 - min(.9, max(0, x / w["ronic"]))               # share of profit left after paying for growth
    n, pv = w["nopat"], 0
    for y in range(1, 6):
        n *= 1 + g; pv += n * keep(g) / (1 + w["wacc"]) ** y
    w["ev"] = pv + n * (1 + gt) * keep(gt) / (w["wacc"] - gt) / (1 + w["wacc"]) ** 5
    v["DCF"] = r2((w["ev"] - f["debt"] + f["cash"]) / sh)
    # earnings
    this = op * (1 - tax) if f["exc"] else f["pat"]
    w["maintainable"] = (this + f["patPrev"]) / 2
    v["ECV"] = r2(w["maintainable"] / ke / sh)
    v["NAV"] = r2(f["equity"] / sh)
    # reliability factors
    w["turnover"] = sum(r[2] for r in c["prices"][:240]) / (sh * 1e7)
    w["growth"] = f["pat"] / f["patPrev"] - 1; w["roe"] = f["pat"] / f["equity"]
    x, d, k = {}, abs(w["growth"]), len(w["peers"])
    x["MP"] = (1.25 if w["turnover"] >= .5 else 1 if w["turnover"] >= .1 else .5) if len(c["prices"]) >= 240 else .9
    x["ECV"] = (1.15 if d <= .15 else .9 if d <= .35 else .65) * (.75 if f["pat"] > f["pbt"] * 1.15 else 1)
    x["DCF"] = .8 * (1.25 if w["growth"] > .15 else .85 if w["growth"] < -.15 else 1) * (.85 if w["roic"] < w["wacc"] else 1)
    x["CCM"] = (1.1 if k >= 5 else 1 if k == 4 else .8 if k == 3 else .5) * (.8 if max(w["peers"].values()) / min(w["peers"].values()) > 3 else 1)
    x["NAV"] = 10 if w["roe"] < ke else 0                              # a starting share, not a factor
    w["factors"] = x
    return v, w


def weights(xa, xb):
    raw = [40 * (xa["MP"] + xb["MP"]) / 2, 20 * (xa["CCM"] + xb["CCM"]) / 2, 20 * (xa["DCF"] + xb["DCF"]) / 2, 20 * (xa["ECV"] + xb["ECV"]) / 2, max(xa["NAV"], xb["NAV"])]
    w = [int(r / sum(raw) * 20 + .5) * 5 for r in raw]
    w = [5 if r > 0 and not i else i for r, i in zip(raw, w)]
    w[w.index(max(w))] += 100 - sum(w)
    return raw, w


def run():
    d = json.load(open(os.path.join(HERE, "worked-example.json"), encoding="utf-8"))
    A, B = d["companies"]["transferee"], d["companies"]["transferor"]
    (va, wa), (vb, wb) = value(A, d["assumptions"]), value(B, d["assumptions"])
    raw, w = weights(wa["factors"], wb["factors"])
    ra, rb = (sum(v[m] * i / 100 for m, i in zip(METHODS, w)) for v in (va, vb))
    r = rb / ra; n = round(1000 / r); sa, sb = A["figures"]["shares"], B["figures"]["shares"]; new = sb * 1000 / n
    return {"values": {"transferee": va, "transferor": vb}, "raw_weights": raw, "weights": w, "relative": [ra, rb], "ratio": r, "stated": [1000, n],
            "ownership_pct": [sa / (sa + new) * 100, new / (sa + new) * 100], "new_shares_cr": new, "market_only_ratio": [1000, round(1000 * va["MP"] / vb["MP"])],
            "market_cap_pct": [wa["market_cap"] / (wa["market_cap"] + wb["market_cap"]) * 100, wb["market_cap"] / (wa["market_cap"] + wb["market_cap"]) * 100],
            "premium_pct": (r / (vb["MP"] / va["MP"]) - 1) * 100, "workings": {"transferee": wa, "transferor": wb}}


if __name__ == "__main__":
    o = run()
    if "--json" not in sys.argv:
        print("Waaree Energies (transferor) into Adani Power (transferee)\n")
    print(json.dumps(o, indent=None if "--json" in sys.argv else 1, ensure_ascii=False))
