"""Suggest method weights for each company, with the reasoning behind every weight.

The advisor never computes values; it reads facts about a company (listing, trading, peers, forecasts,
earnings history, asset intensity) and scores how reliable each method is for that company:

    3 = strong basis   2 = reasonable basis   1 = weak basis   0 = not usable

Weights are the scores scaled to 100%, rounded to 5%. Every score comes with the facts that set it,
and the advisor says what would change its suggestion. The Registered Valuer decides the weights;
this is a starting point with reasons, not a decision (see docs/design/ai-weights-and-fairness.md).
"""
from statistics import mean, pstdev

METHODS = ["market", "ccm", "dcf", "ecv", "nav"]
NAMES = {"market": "Market price", "ccm": "Comparable companies (EV/EBITDA)", "dcf": "Discounted cash flow",
         "ecv": "Earnings capitalisation", "nav": "Net asset value"}
STRENGTH = {3: "strong basis", 2: "reasonable basis", 1: "weak basis", 0: "not usable"}

MIN_PEERS, GOOD_PEERS = 3, 5
MIN_FORECAST_YEARS = 3
ASSET_HEAVY = 0.60          # fixed assets / total assets at or above this is asset-heavy
VOLATILE_CV = 0.50          # coefficient of variation of PBT above this is volatile


def _round_to_5(scores):
    """Scale scores to percentages that are multiples of 5 and add up to exactly 100."""
    total = sum(scores.values())
    raw = {m: scores[m] * 100 / total for m in METHODS}
    base = {m: int(raw[m] // 5) * 5 for m in METHODS}
    left = 100 - sum(base.values())
    for m in sorted(METHODS, key=lambda m: raw[m] - base[m], reverse=True):
        if left <= 0:
            break
        if scores[m] > 0:
            base[m] += 5
            left -= 5
    return {m: base[m] / 100 for m in METHODS}


def company_facts(c, peers):
    """The facts the advisor reasons from. Missing optional inputs stay None and lower confidence."""
    pbt = list(c.get("pbt_history", []))
    for adj in c.get("pbt_adjustments", []):
        if 0 < adj["year"] <= len(pbt):
            pbt[adj["year"] - 1] += adj["amount"]
    avg = mean(pbt) if pbt else None
    cv = (pstdev(pbt) / avg) if pbt and avg and avg > 0 and len(pbt) > 1 else None
    fa, ta = c.get("fixed_assets"), c.get("total_assets")
    return {
        "listed": c.get("listed", True),
        "frequently_traded": c.get("listed", True) and not c.get("infrequently_traded", False),
        "peers": len(peers),
        "ebitda_positive": c.get("ebitda", 0) > 0,
        "forecast_years": len(c.get("fcf_forecast", [])),
        "wacc_above_growth": c.get("wacc", 0) > c.get("terminal_growth", 0),
        "history_years": c.get("years_of_history") or len(pbt),
        "pbt_years": len(pbt),
        "loss_years": sum(1 for p in pbt if p <= 0),
        "pbt_cv": cv,
        "asset_intensity": (fa / ta) if fa is not None and ta else None,
        "property_fair_valued": c.get("property_fair_valued"),
    }


def suggest(c, peers, counterpart=None, issuer=False):
    """Suggested weights for one company.

    counterpart: the other company in the merger (used for the SEBI pricing rule).
    issuer: True for the company issuing shares (the transferee).
    Returns dict: weights, scores, reasons {method: text}, facts, would_change [text], confidence, override.
    """
    f = company_facts(c, peers)
    scores, why, change = {}, {}, []

    # SEBI ICDR: a listed issuer allotting shares to a select group (here the unlisted counterpart's
    # shareholders) may not issue below the regulation 164 minimum price, so the market price governs.
    if issuer and f["listed"] and counterpart is not None and not counterpart.get("listed", True):
        if f["frequently_traded"]:
            weights = {m: 0.0 for m in METHODS}
            weights["market"] = 1.0
            reasons = {m: "Not adopted: the issue price is set by the SEBI minimum price, so other methods "
                          "are shown for reference only." for m in METHODS}
            reasons["market"] = ("Adopted (100%): the company is listed and frequently traded, and it is issuing "
                                 "shares to the shareholders of an unlisted company. Under regulation 164 of the "
                                 "SEBI ICDR Regulations the price cannot be below the higher of the 90-day and "
                                 "10-day volume-weighted average prices, so the market price is the value per share.")
            return {"weights": weights, "scores": {m: (3 if m == "market" else 0) for m in METHODS},
                    "reasons": reasons, "facts": f, "confidence": "High", "override": "sebi_icdr_164",
                    "would_change": ["If the other company were also listed, the SEBI minimum price would not "
                                     "bind and a multi-method weighting could be used.",
                                     "If the share became infrequently traded, SEBI's valuation-based pricing route "
                                     "for infrequently traded shares would apply instead."]}

    # Market price
    if not f["listed"]:
        scores["market"], why["market"] = 0, "the company is not listed, so there is no market price"
    elif not f["frequently_traded"]:
        scores["market"], why["market"] = 0, ("the share is infrequently traded (under 10% of shares traded in "
                                               "240 trading days), so the price is not a reliable measure")
        change.append("If trading picked up to at least 10% of shares in 240 trading days, the market price "
                      "could carry weight.")
    else:
        scores["market"], why["market"] = 3, "the share is listed and frequently traded, so the price reflects informed buyers and sellers"

    # Comparable companies
    if f["peers"] < MIN_PEERS:
        scores["ccm"], why["ccm"] = 0, f"only {f['peers']} comparable listed peers (need at least {MIN_PEERS})"
        change.append(f"If at least {MIN_PEERS} comparable listed peers were identified, the comparable "
                      "companies method could carry weight.")
    elif not f["ebitda_positive"]:
        scores["ccm"], why["ccm"] = 0, "EBITDA is not positive, so an EV/EBITDA multiple gives no meaningful value"
    else:
        s = 3 if f["peers"] >= GOOD_PEERS else 2
        scores["ccm"], why["ccm"] = s, f"{f['peers']} comparable listed peers and positive EBITDA"

    # DCF
    if f["forecast_years"] < MIN_FORECAST_YEARS:
        scores["dcf"], why["dcf"] = 0, f"no reliable forecast of at least {MIN_FORECAST_YEARS} years"
        change.append("If management provided forecasts of at least 3 years, DCF could carry weight.")
    elif not f["wacc_above_growth"]:
        scores["dcf"], why["dcf"] = 0, "WACC is not above terminal growth, so the terminal value is not valid"
    elif f["history_years"] < 3:
        scores["dcf"], why["dcf"] = 1, (f"a {f['forecast_years']}-year forecast exists but only "
                                        f"{f['history_years']} year(s) of history to test it against")
    else:
        scores["dcf"], why["dcf"] = 2, (f"a {f['forecast_years']}-year forecast and {f['history_years']} years "
                                        "of history to test it against")

    # Earnings capitalisation
    if f["pbt_years"] < 2:
        scores["ecv"], why["ecv"] = 0, "fewer than 2 years of profit history"
        change.append("With at least 2-3 years of profit history, earnings capitalisation could carry weight.")
    elif f["loss_years"]:
        scores["ecv"], why["ecv"] = 1, f"{f['loss_years']} loss year(s) in {f['pbt_years']}, so maintainable profit is uncertain"
    elif f["pbt_cv"] is not None and f["pbt_cv"] > VOLATILE_CV:
        scores["ecv"], why["ecv"] = 1, f"profits are volatile (variation {f['pbt_cv']:.0%} of the average)"
    else:
        scores["ecv"], why["ecv"] = 2, f"{f['pbt_years']} years of stable profits"

    # Net asset value
    earnings_weak = scores["ecv"] <= 1 and scores["dcf"] <= 1
    ai = f["asset_intensity"]
    if ai is not None and ai >= ASSET_HEAVY:
        scores["nav"] = 3
        why["nav"] = f"the company is asset-heavy (fixed assets are {ai:.0%} of total assets)"
        if not f["property_fair_valued"]:
            why["nav"] += "; property is at book value, so get a registered valuer's property valuation"
            change.append("A registered valuer's property valuation would make net asset value more reliable.")
    elif earnings_weak:
        scores["nav"], why["nav"] = 2, "earnings-based methods are weak, so asset backing is the firmer measure"
    else:
        scores["nav"], why["nav"] = 0, ("the company is a profitable going concern whose assets are used to earn, "
                                        "not to be sold, so earnings and market methods are more relevant")
        if ai is None:
            change.append("If the company proved asset-heavy (give fixed and total assets), net asset value "
                          "would carry weight.")

    if sum(scores.values()) == 0:
        scores["nav"], why["nav"] = 1, "no other method has a usable basis, so net asset value is the fallback"

    weights = _round_to_5(scores)
    reasons = {}
    for m in METHODS:
        if weights[m] > 0:
            reasons[m] = f"Adopted ({weights[m]:.0%}, {STRENGTH[scores[m]]}): {why[m]}."
        else:
            reasons[m] = f"Not adopted: {why[m]}."

    usable = sum(1 for s in scores.values() if s >= 2)
    missing = [k for k in ("asset_intensity",) if f[k] is None]
    if usable >= 2 and not missing:
        confidence = "High"
    elif usable >= 2 or (usable == 1 and not missing):
        confidence = "Medium"
    else:
        confidence = "Low"
    if missing:
        change.append("Give fixed assets and total assets so the advisor can test whether the company is asset-heavy.")

    return {"weights": weights, "scores": scores, "reasons": reasons, "facts": f,
            "would_change": change, "confidence": confidence, "override": None}


def suggest_pair(a, b, peers):
    """Suggestions for the transferee (a, issuer) and transferor (b)."""
    return {"a": suggest(a, peers, counterpart=b, issuer=True),
            "b": suggest(b, peers, counterpart=a, issuer=False)}


def advice_markdown(c, advice):
    """Readable block for the report and the app."""
    lines = [f"**{c['name']}**: confidence {advice['confidence']}", "",
             "| Method | Suggested weight | Basis |", "|---|---|---|"]
    for m in METHODS:
        lines.append(f"| {NAMES[m]} | {advice['weights'][m]:.0%} | {STRENGTH[advice['scores'][m]]} |")
    lines.append("")
    lines += [f"- {NAMES[m]}: {advice['reasons'][m]}" for m in METHODS]
    if advice["would_change"]:
        lines += ["", "What would change this suggestion:"] + [f"- {x}" for x in advice["would_change"]]
    return "\n".join(lines)
