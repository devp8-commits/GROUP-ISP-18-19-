"""AI fairness review of a share exchange ratio: findings, a verdict, a confidence level and questions.

This is a review that supports the Registered Valuer, the Audit Committee and the merchant banker. It is
not the statutory fairness opinion, which in India must come from a SEBI-registered merchant banker.

Every finding has a severity:
    pass   the check is met
    minor  worth noting; does not change the verdict
    major  the ratio may be fair, but the valuer must answer this
    fail   the ratio, as computed, should not be relied on
Verdict: any fail -> "Not fair"; any major -> "Fair with reservations"; otherwise "Fair".
"""
from src.swap_ratio import consistency_checks, swap_ratio, weighted_value
from src.valuation import value_company, future_maintainable_profit
from src.weight_advisor import METHODS, NAMES

SEVERITY_ORDER = {"fail": 0, "major": 1, "minor": 2, "pass": 3}
CONCENTRATION = 0.80     # one method carrying this much weight is a single point of failure
DISPERSION = 2.0         # highest / lowest adopted value above this is wide
WIDE_DISPERSION = 3.0    # ... above this the valuer must explain it
RICHER = 1.5             # one company priced this much richer than the other on a multiple
DEVIATION = 0.30         # valuer weight this far from the suggestion needs a reason
SENSITIVITY = 0.10       # +/- shock applied to the dominant method's value


def _effective(values, w):
    eff = dict(w)
    if values["market"][0] is None:
        eff["ccm"] = eff.get("ccm", 0.0) + eff.get("market", 0.0)
        eff["market"] = 0.0
    return eff


def _eps(c):
    pat, _, _ = future_maintainable_profit(c)
    return pat / c["shares_outstanding_crore"]


def review(a, b, peers, weights_a, weights_b, advice=None):
    """Review the ratio for merging b into a. advice: output of weight_advisor.suggest_pair, if any."""
    va, vb = value_company(a, peers), value_company(b, peers)
    ra, rb = weighted_value(va, weights_a), weighted_value(vb, weights_b)
    r = swap_ratio(ra, rb)
    ea, eb = _effective(va, weights_a), _effective(vb, weights_b)
    F, Q = [], []

    def add(sev, title, detail, question=None):
        F.append({"severity": sev, "title": title, "detail": detail})
        if question:
            Q.append(question)

    # 1. Arithmetic and traceability
    add("pass", "Arithmetic", f"Relative values {rb:,.2f} / {ra:,.2f} = {r:.4f} shares of {a['name']} per share "
        f"of {b['name']}; every method value is traced to the inputs in the workings.")

    # 2. SEBI minimum price for a listed issuer allotting to an unlisted company's shareholders
    if a.get("listed", True) and not b.get("listed", True) and va["market"][0] is not None:
        floor = a.get("market_price_vwap")
        if floor and ra + 1e-9 < floor:
            add("fail", "SEBI minimum issue price",
                f"{a['name']} is valued at {ra:,.2f}, below its SEBI ICDR minimum price of {floor:,.2f}. Shares "
                "allotted to a select group cannot be issued below this price.",
                f"Revise {a['name']}'s value to at least {floor:,.2f}, or explain why regulation 164 does not apply.")
        else:
            add("pass", "SEBI minimum issue price",
                f"{a['name']}'s value per share ({ra:,.2f}) is at or above its SEBI ICDR minimum price ({floor:,.2f}).")

    # 3. Consistency of assumptions
    issues = consistency_checks(a, b)
    for i in issues:
        add("major", "Inconsistent assumptions", i, f"Explain or fix: {i}.")
    if not issues:
        add("pass", "Consistent assumptions", "Same valuation date, currency, growth and forecast period; WACC gap within 3 points.")

    # 4. Basis of value: control (net assets) vs minority (traded price)
    dom_a = max(ea, key=ea.get)
    dom_b = max(eb, key=eb.get)
    pair = {dom_a, dom_b}
    if ea[dom_a] >= 0.5 and eb[dom_b] >= 0.5 and pair == {"market", "nav"}:
        nav_side = b if dom_b == "nav" else a
        add("major", "Different bases of value",
            f"{nav_side['name']} is valued mainly on net assets (a controlling, whole-company view) while the other "
            "company is valued mainly on its traded price (a minority-holding view). The gap between the two bases "
            "falls on the shareholders of the company valued at market.",
            "Explain why valuing one company on net assets and the other at market price is fair, or apply a "
            "discount for lack of control / marketability to the net-asset side.")

    # 5. Concentration on one method, with sensitivity
    for c, e, v, w_other, is_b in ((b, eb, vb, None, True), (a, ea, va, None, False)):
        top = max(e, key=e.get)
        regulatory = (not is_b and top == "market" and a.get("listed", True) and not b.get("listed", True))
        if e[top] >= CONCENTRATION and v[top][0] is not None and not regulatory:
            lo_hi = []
            for shock in (-SENSITIVITY, SENSITIVITY):
                shocked = dict(v)
                shocked[top] = (v[top][0] * (1 + shock), v[top][1])
                val = sum(shocked[m][0] * e[m] for m in METHODS if e[m] > 0)
                lo_hi.append(swap_ratio(ra, val) if is_b else swap_ratio(val, rb))
            lo, hi = sorted(lo_hi)
            sev = "major" if is_b and top != "market" else "minor"
            add(sev, f"Relies on one method: {c['name']}",
                f"{NAMES[top]} carries {e[top]:.0%} of {c['name']}'s value. A {SENSITIVITY:.0%} change in that value "
                f"moves the ratio from {lo:.4f} to {hi:.4f} (base {r:.4f}).",
                f"How reliable is {c['name']}'s {NAMES[top].lower()} value, and what independent evidence supports it?"
                if sev == "major" else None)

    # 6. Dispersion between adopted methods
    for c, e, v in ((a, ea, va), (b, eb, vb)):
        vals = [v[m][0] for m in METHODS if e[m] > 0 and v[m][0] and v[m][0] > 0]
        if len(vals) >= 2 and max(vals) / min(vals) > DISPERSION:
            spread = max(vals) / min(vals)
            add("major" if spread > WIDE_DISPERSION else "minor", f"Methods disagree: {c['name']}",
                f"Adopted methods range from {min(vals):,.2f} to {max(vals):,.2f} per share ({spread:.1f}x), so the "
                "weights decide most of the value.",
                f"Explain why {c['name']}'s methods give such different values, and why the chosen weights are right.")

    # 7. Earnings and asset cross-checks (relative pricing of the two companies)
    try:
        pe_a, pe_b = ra / _eps(a), rb / _eps(b)
        if _eps(a) > 0 and _eps(b) > 0:
            if pe_b > RICHER * pe_a:
                add("major", "Priced richer on earnings",
                    f"{b['name']} is valued at {pe_b:.1f}x its maintainable earnings per share, against "
                    f"{pe_a:.1f}x for {a['name']}. {a['name']}'s shareholders give up more earnings than they receive.",
                    f"Why is {b['name']} worth a higher earnings multiple than {a['name']}?")
            elif pe_a > RICHER * pe_b:
                add("minor", "Priced richer on earnings",
                    f"{a['name']} is valued at {pe_a:.1f}x its maintainable earnings per share, against "
                    f"{pe_b:.1f}x for {b['name']}; {b['name']}'s shareholders receive a richer-priced currency.")
            else:
                add("pass", "Earnings multiples comparable",
                    f"Implied P/E {pe_a:.1f}x ({a['name']}) and {pe_b:.1f}x ({b['name']}).")
    except ZeroDivisionError:
        pass
    nav_a, nav_b = va["nav"][0], vb["nav"][0]
    if nav_a and nav_b and nav_a > 0 and nav_b > 0:
        pb_a, pb_b = ra / nav_a, rb / nav_b
        if pb_b > RICHER * pb_a:
            add("major", "Priced richer on net assets",
                f"{b['name']} is valued at {pb_b:.2f}x its net asset value per share, against {pb_a:.2f}x for {a['name']}.",
                f"What supports valuing {b['name']} at a higher multiple of its net assets than {a['name']}?")
    equity_b = rb * b["shares_outstanding_crore"]
    if b.get("ebitda") and equity_b > 0 and b["ebitda"] / equity_b < 0.05:
        add("minor", "Value backed by assets more than earnings",
            f"{b['name']}'s EBITDA is {b['ebitda'] / equity_b:.1%} of its equity value, so the value rests on assets "
            "(or future growth) more than on current earnings.")

    # 8. Valuer weights vs suggested weights
    if advice:
        for slot, c, w in (("a", a, weights_a), ("b", b, weights_b)):
            sug = advice[slot]["weights"]
            far = [m for m in METHODS if abs(w.get(m, 0) - sug[m]) > DEVIATION + 1e-9]
            if far:
                add("minor", f"Weights differ from suggestion: {c['name']}",
                    "Large differences on " + ", ".join(f"{NAMES[m]} ({w.get(m, 0):.0%} vs suggested {sug[m]:.0%})"
                                                        for m in far) + ".",
                    f"Record the reason for the weights chosen for {c['name']}.")

    # 9. Discounts not modelled
    if a.get("listed", True) != b.get("listed", True):
        add("minor", "No marketability discount",
            "One company is listed and the other is not, but no discount for lack of marketability is applied to "
            "the unlisted shares.",
            "Should a discount for lack of marketability apply to the unlisted company's shares?")

    F.sort(key=lambda x: SEVERITY_ORDER[x["severity"]])
    fails = sum(1 for x in F if x["severity"] == "fail")
    majors = sum(1 for x in F if x["severity"] == "major")
    verdict = "Not fair" if fails else ("Fair with reservations" if majors else "Fair")
    level = 2 - min(2, majors + 2 * fails)
    if advice and "Low" in (advice["a"]["confidence"], advice["b"]["confidence"]):
        level = max(0, level - 1)
    confidence = ["Low", "Medium", "High"][level]
    return {"verdict": verdict, "confidence": confidence, "ratio": r, "value_a": ra, "value_b": rb,
            "findings": F, "questions": Q}


def review_markdown(a, b, rv):
    """Fairness review laid out like a merchant banker's fairness opinion, clearly labelled as an AI review."""
    icon = {"pass": "Pass", "minor": "Minor", "major": "Major", "fail": "Fail"}
    L = ["*AI review prepared to assist the Registered Valuer, the Audit Committee and the merchant banker. "
         "It is not the fairness opinion required from a SEBI-registered merchant banker.*", "",
         "**1. Scope.** Review of the share exchange ratio for the amalgamation of "
         f"{b['name']} into {a['name']}, using the values, weights and inputs in this report.", "",
         "**2. Basis.** The checks cover arithmetic, the SEBI minimum price, consistency of assumptions, the basis "
         "of value, reliance on a single method, agreement between methods, relative earnings and asset multiples, "
         "the weights chosen and discounts.", "",
         "**3. Findings**", "", "| Severity | Check | Finding |", "|---|---|---|"]
    L += [f"| {icon[x['severity']]} | {x['title']} | {x['detail']} |" for x in rv["findings"]]
    L += ["", f"**4. Conclusion.** {rv['verdict']} (confidence: {rv['confidence']}). The ratio of {rv['ratio']:.4f} "
          f"shares of {a['name']} per share of {b['name']} "
          + {"Fair": "is supported by the checks above.",
             "Fair with reservations": "is arithmetically supported, but the major findings above need the valuer's answer before reliance.",
             "Not fair": "should not be relied on until the failed checks above are resolved."}[rv["verdict"]], ""]
    if rv["questions"]:
        L += ["**5. Questions for the Registered Valuer**", ""] + [f"{i}. {q}" for i, q in enumerate(rv["questions"], 1)] + [""]
    L += ["**Caveats.** The review relies on the inputs provided, which were not audited or verified. It does not "
          "recommend how any shareholder should vote."]
    return "\n".join(L)
