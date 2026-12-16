"""Draft report in the format Indian registered valuers use for a share exchange ratio.

Structure follows:
- Rule 8(3) of the Companies (Registered Valuers and Valuation) Rules, 2017 (what a report must state),
- the stock exchanges' "Computation of Fair Share Exchange Ratio" table (value per share and weight by
  approach for each company, relative value per share, exchange ratio rounded off),
- the usual section order of published share exchange ratio reports.
See docs/engineering/report-format.md.

Anything the input files cannot tell us (valuer identity, appointment date, conflicts) is left as a
[TO COMPLETE] placeholder for the valuer. Writes nothing itself.
"""
from datetime import date

from src.swap_ratio import consistency_checks, swap_ratio, weighted_value
from src.valuation import value_company
from src.weight_advisor import advice_markdown
from src.fairness_review import review_markdown

APPROACHES = [
    ("Market approach", [("market", "Market price method (VWAP)"),
                         ("ccm", "Comparable companies method (EV/EBITDA)")]),
    ("Income approach", [("dcf", "Discounted cash flow method"),
                         ("ecv", "Earnings capitalisation method")]),
    ("Asset approach", [("nav", "Net asset value method")]),
]

USED_REASON = {
    "market": "Both companies' shares are listed and frequently traded, so the market price reflects "
              "informed buyers and sellers.",
    "ccm": "Listed peers in the same industry give a market view of value through their EV/EBITDA multiples.",
    "dcf": "Management forecasts of free cash flow are available, and the companies merge as going concerns.",
    "ecv": "The companies have a record of profits, which after normalisation indicate maintainable earnings.",
    "nav": "Considered as asset backing for the relative value.",
}
NIL_REASON = {
    "nav": "The companies are valued as going concerns, and their operating assets are meant to earn rather "
           "than be sold, so the asset approach is given nil weight.",
}
TODO = "[TO COMPLETE]"


def effective_weights(values, weights):
    """Weights as actually applied: an unused market price passes its weight to CCM."""
    eff = dict(weights)
    if values["market"][0] is None:
        eff["ccm"] = eff.get("ccm", 0.0) + eff.pop("market", 0.0)
        eff["market"] = 0.0
    return eff


def simple_ratio(r, max_den=1000, tol=0.0025):
    """Smallest whole-number ratio n:d with n/d within tol of r (relative). Returns (n, d)."""
    for d in range(1, max_den + 1):
        n = round(r * d)
        if n >= 1 and abs(n / d - r) / r <= tol:
            return n, d
    return round(r * max_den), max_den


def ratio_per_1000(r):
    """Real-practice format: fix one side at 1000 shares and state the other in whole shares.
    Returns (shares of the transferee, shares of the transferor)."""
    if r < 1:
        return 1000, round(1000 / r)
    return round(r * 1000), 1000


def _fv(c):
    return f"₹{c['face_value']:g}"


def _v(x):
    return "NA" if x is None else f"{x:,.2f}"


def _approach_rows(va, vb, wa, wb):
    rows = []
    for approach, methods in APPROACHES:
        for i, (key, label) in enumerate(methods):
            rows.append(f"| {approach if i == 0 else ''} | {label} | {_v(va[key][0])} | {wa[key]:.0%} "
                        f"| {_v(vb[key][0])} | {wb[key]:.0%} |")
    return rows


def build_valuer_report(a, b, peers, weights, engagement=None, approvals=None, sources=None,
                        generated=None, weight_set="base", company_weights=None, advice=None, review=None,
                        ratio_style="per_1000"):
    """Return the draft report (Markdown) recommending the exchange ratio for merging b into a.

    engagement: optional dict with valuer_name, valuer_reg_no, appointing_authority, appointment_date,
                report_date, other_experts, interest_disclosure, inspections.
    approvals:  optional dict with gate1 {by, at, weights_changed} and gate2 {by, reg_no, at, final_n, final_d}.
    sources:    optional list of (file name, what it contained) for the sources section.
    company_weights: optional {"a": weights, "b": weights} when the two companies are weighted differently.
    advice:     optional weight_advisor.suggest_pair output (reasons used in section 5; Annexure 5).
    review:     optional fairness_review.review output (Annexure 6).
    ratio_style: "per_1000" (1000 shares of one side, real practice) or "simple" (smallest whole ratio).
    """
    e = {k: v for k, v in (engagement or {}).items() if v}
    approvals = approvals or {}
    generated = generated or date.today()
    w = weights[weight_set] if weight_set in weights else weights["base"]
    w_a = (company_weights or {}).get("a", w)
    w_b = (company_weights or {}).get("b", w)
    va, vb = value_company(a, peers), value_company(b, peers)
    wa, wb = effective_weights(va, w_a), effective_weights(vb, w_b)
    rva, rvb = weighted_value(va, w_a), weighted_value(vb, w_b)
    r = swap_ratio(rva, rvb)
    n, d = ratio_per_1000(r) if ratio_style == "per_1000" else simple_ratio(r)
    signed = "gate2" in approvals
    if signed:
        n, d = approvals["gate2"].get("final_n", n), approvals["gate2"].get("final_d", d)
    issues = consistency_checks(a, b)
    A, B = a["name"], b["name"]

    status = (f"**Signed off by {approvals['gate2']['by']} ({approvals['gate2'].get('reg_no') or TODO}) on "
              f"{approvals['gate2']['at']}.** Prepared with the FinValue; the Registered Valuer is "
              f"responsible for its contents."
              if signed else
              "**DRAFT for review by a Registered Valuer; not a final opinion.** Prepared automatically by the "
              "FinValue from the uploaded files. Gaps the valuer must fill are marked as to complete.")

    L = [f"# Report on recommendation of fair share exchange ratio", "",
         f"Proposed amalgamation of **{B}** (\"Transferor Company\") into **{A}** (\"Transferee Company\")", "",
         status, "",
         "| Item | Detail |", "|---|---|",
         f"| To | The Board of Directors of {A} and of {B} |",
         f"| Registered Valuer | {e.get('valuer_name', TODO)} (IBBI registration no. {e.get('valuer_reg_no', TODO)}) |",
         f"| Appointing authority | {e.get('appointing_authority', 'Boards of Directors of both companies ' + TODO)} |",
         f"| Date of appointment | {e.get('appointment_date', TODO)} |",
         f"| Valuation date | {a['valuation_date']} |",
         f"| Date of report | {e.get('report_date', str(generated))} |", ""]

    # 1. Background
    L += ["## 1. Background, purpose and scope", "",
          f"1.1 The managements of {A} and {B} propose a scheme of amalgamation of {B} into {A} under "
          f"sections 230 to 232 of the Companies Act, 2013 (the \"Scheme\"). On the Scheme becoming effective, "
          f"the shareholders of {B} will receive equity shares of {A} in exchange for their shares.", "",
          f"1.2 **{A}**: {a.get('business_description', TODO + ' business description')}", "",
          f"1.3 **{B}**: {b.get('business_description', TODO + ' business description')}", "",
          f"1.4 **Purpose.** This report recommends a fair share exchange ratio for the Scheme, to be placed "
          f"before the Audit Committee and the Board of Directors of each company. It must not be used for "
          f"any other purpose.", "",
          "1.5 **Basis and premise of value.** The exercise determines the *relative* value of the equity "
          "shares of the two companies, not their absolute value, on a going-concern premise.", "",
          f"1.6 **Identity of valuer and other experts.** {e.get('valuer_name', TODO)}; other experts relied on: "
          f"{e.get('other_experts', 'none ' + TODO)}.", "",
          f"1.7 **Disclosure of interest.** {e.get('interest_disclosure', TODO + ' state that the valuer has no interest or conflict in the companies, or describe it')}", ""]

    # 2. Share capital
    L += ["## 2. Share capital", "",
          "| | " + A + " | " + B + " |", "|---|---|---|",
          f"| Face value per equity share | {_fv(a)} | {_fv(b)} |",
          f"| Equity shares outstanding (crore) | {a['shares_outstanding_crore']:g} | {b['shares_outstanding_crore']:g} |",
          f"| Partly paid shares (crore) | {a['partly_paid_shares']:g} | {b['partly_paid_shares']:g} |",
          f"| Preference share capital (INR crore) | {a['preference_capital']:g} | {b['preference_capital']:g} |", ""]

    # 3. Sources
    L += ["## 3. Sources of information", "",
          "The following information was provided by the managements and used in this report:", ""]
    if sources:
        L += [f"- {name}: {what}" for name, what in sources]
    else:
        L += [f"- {a.get('source_note', TODO)}", f"- {b.get('source_note', TODO)}"]
    L += ["- Peer EV/EBITDA multiples: " + ", ".join(f"{p['peer']} {p['ev_ebitda']:g}x" for p in peers), "",
          "This information has not been audited or independently verified.", ""]

    # 4. Procedures
    L += ["## 4. Procedures adopted and valuation standards", "",
          "The valuation follows the ICAI Valuation Standards 2018. The procedures were:", "",
          "1. Read the financial information and share price history of both companies.",
          "2. Checked that both valuations use consistent assumptions (valuation date, currency, terminal "
          "growth, forecast period, WACC gap within 3 points, WACC above growth). Result: "
          + ("no issues found." if not issues else f"{len(issues)} issue(s): " + "; ".join(issues) + "."),
          "3. Valued each company under the market, income and asset approaches (section 5).",
          "4. Weighted the values to arrive at the relative value per share and the share exchange ratio "
          "(section 7), and tested other weightings (Annexure 1).", "",
          f"**Inspections and investigations.** {e.get('inspections', TODO + ' state any site visits, management discussions or investigations undertaken')}", ""]

    # 5. Approach
    L += ["## 5. Valuation approach and methodology", ""]
    if advice:
        L += ["The weight for each method was set for each company from its own facts. The reasons are below; "
              "the full suggestion, with what would change it, is in Annexure 5.", ""]
    for approach, methods in APPROACHES:
        L += [f"**{approach}**", ""]
        for key, label in methods:
            if advice:
                parts = []
                for c, slot, used in ((a, "a", w_a), (b, "b", w_b)):
                    sug = advice[slot]["weights"][key]
                    why = advice[slot]["reasons"][key]
                    if abs(used.get(key, 0) - sug) > 1e-9:
                        why = (f"Weight {used.get(key, 0):.0%} set by the Registered Valuer (suggested {sug:.0%}). "
                               + why)
                    parts.append(f"{c['name']}: {why}")
                L.append(f"- *{label}.* " + " ".join(parts))
                continue
            used_a, used_b = wa[key] > 0, wb[key] > 0
            if key == "market" and (a.get("infrequently_traded") or b.get("infrequently_traded")):
                who = [c["name"] for c in (a, b) if c.get("infrequently_traded")]
                reason = (f"Not adopted for {', '.join(who)}: shares infrequently traded, so the market price is "
                          f"kept in the background only and its weight passes to the comparable companies method.")
                if used_a or used_b:
                    reason = USED_REASON[key] + " " + reason
            elif used_a or used_b:
                reason = "Adopted. " + USED_REASON[key]
            else:
                reason = "Not adopted (nil weight). " + NIL_REASON.get(key, TODO + " state why this method is not used")
            L.append(f"- *{label}.* {reason}")
        L.append("")
    for c in (a, b):
        notes = c.get("market_notes")
        if notes:
            L += [f"Market price data for {c['name']}: " + "; ".join(notes) + ".", ""]

    # 6. Major factors
    names = {k: lbl for _, ms in APPROACHES for k, lbl in ms}

    def _top(ww):
        return ", ".join(f"{names[k]} {wt:.0%}" for wt, k in sorted(((ww[k], k) for k in ww if ww[k] > 0), reverse=True))
    L += ["## 6. Major factors that influenced the valuation", "",
          (f"- Weights: {_top(w_a)}." if w_a == w_b else f"- Weights: {A}: {_top(w_a)}; {B}: {_top(w_b)}."),
          f"- DCF assumptions: WACC {a['wacc']:.1%} ({A}) and {b['wacc']:.1%} ({B}); terminal growth "
          f"{a['terminal_growth']:.1%} and {b['terminal_growth']:.1%}; {len(a['fcf_forecast'])}-year forecasts.",
          f"- Earnings: capitalisation rate {a['capitalisation_rate']:.0%} ({A}) and {b['capitalisation_rate']:.0%} "
          f"({B}); tax rate {a['tax_rate']:.0%} and {b['tax_rate']:.0%}.",
          f"- Comparable companies: median peer EV/EBITDA of {len(peers)} peers.", ""]

    # 7. Computation
    L += ["## 7. Computation of fair share exchange ratio", "",
          f"| Valuation approach | Method | {A}: value per share (INR) | Weight | {B}: value per share (INR) | Weight |",
          "|---|---|---|---|---|---|"]
    L += _approach_rows(va, vb, wa, wb)
    L += [f"| **Relative value per share** | | **{rva:,.2f}** | **100%** | **{rvb:,.2f}** | **100%** |",
          f"| **Exchange ratio (rounded off)** | | | | | **{n} : {d}** |", "",
          f"Exchange ratio = relative value per share of {B} / relative value per share of {A} = "
          f"{rvb:,.2f} / {rva:,.2f} = {r:.4f}, i.e. {n} equity shares of {A} for every {d} of {B} "
          f"({n / d:.4f}, {abs(n / d - r) / r:.2%} from the computed ratio). Fractional entitlements are "
          f"consolidated and allotted to a trustee, who sells them and distributes the proceeds.", ""]

    # 8. Recommendation
    L += ["## 8. Recommendation", "",
          f"On the basis set out in this report, the fair share exchange ratio for the proposed amalgamation of "
          f"{B} into {A} is:", "",
          f"> **{n} ({_words(n)}) equity share{'s' if n != 1 else ''} of {A} of {_fv(a)} each fully paid up for every "
          f"{d} ({_words(d)}) equity share{'s' if d != 1 else ''} of {B} of {_fv(b)} each fully paid up.**", ""]
    if not signed:
        L += ["The Registered Valuer chooses the final ratio after reviewing the weights, the assumptions and the "
              "range in Annexure 1.", ""]

    # 9. Restrictions
    L += ["## 9. Restrictions on use", "",
          "This report is for the Boards of Directors of the two companies and for filing with the stock "
          "exchanges, SEBI and the National Company Law Tribunal in connection with the Scheme. It must not be "
          "used, quoted or relied on for any other purpose or by anyone else.", ""]

    # 10. Caveats
    L += ["## 10. Caveats, limitations and disclaimers", "",
          "These explain the limits of the exercise; they do not limit the valuer's responsibility for the report.", "",
          "- The valuation relies on financial information, forecasts and share prices provided by the "
          "managements, which have not been audited or verified.",
          "- Forecasts are management estimates; actual results may differ, and the DCF value is sensitive to "
          "WACC and terminal growth.",
          "- No legal, tax or title due diligence was carried out.",
          "- The ratio reflects relative values on the valuation date; events after that date are not considered.",
          "- Figures are rounded to two decimals; totals may differ slightly because of rounding.", ""]

    # Annexures
    weight_sets = {"base": weights["base"], **weights.get("scenarios", {})}
    ratios = {name: swap_ratio(weighted_value(va, ws), weighted_value(vb, ws)) for name, ws in weight_sets.items()}
    if company_weights:
        weight_set = None
        ratios = {"used (per company)": r, **ratios}
    L += ["## Annexure 1: Sensitivity to method weights", "",
          "| Weight set | Market / CCM / DCF / ECV / NAV | Shares of " + A + " per share of " + B + " |",
          "|---|---|---|"]
    if company_weights:
        L.append(f"| used (per company) | {A}: " + " / ".join(f"{w_a[k]:.0%}" for k in ("market", "ccm", "dcf", "ecv", "nav"))
                 + f"; {B}: " + " / ".join(f"{w_b[k]:.0%}" for k in ("market", "ccm", "dcf", "ecv", "nav"))
                 + f" | {r:.4f} |")
    for name, ws in weight_sets.items():
        L.append(f"| {name}{' (used)' if name == weight_set else ''} | "
                 + " / ".join(f"{ws[k]:.0%}" for k in ("market", "ccm", "dcf", "ecv", "nav"))
                 + f" | {ratios[name]:.4f} |")
    L += ["", f"Range: {min(ratios.values()):.4f} to {max(ratios.values()):.4f}.", ""]

    L += ["## Annexure 2: Workings", ""]
    for c, v in ((a, va), (b, vb)):
        L += [f"**{c['name']}** (source: {c.get('source_note', TODO)})", ""]
        L += [f"- {names[k]}: {v[k][1]}" for k in names]
        L.append("")

    rule = [
        ("(a) Background information of the asset", "Section 1.2, 1.3 and 2",
         bool(a.get("business_description") and b.get("business_description"))),
        ("(b) Purpose of valuation and appointing authority", "Section 1.4 and header",
         "appointing_authority" in e),
        ("(c) Identity of the valuer and other experts", "Header and section 1.6",
         "valuer_name" in e and "other_experts" in e),
        ("(d) Disclosure of valuer interest or conflict", "Section 1.7", "interest_disclosure" in e),
        ("(e) Date of appointment, valuation date and date of report", "Header", "appointment_date" in e),
        ("(f) Inspections and investigations undertaken", "Section 4", "inspections" in e),
        ("(g) Nature and sources of information used", "Section 3", True),
        ("(h) Procedures adopted and valuation standards followed", "Section 4", True),
        ("(i) Restrictions on use of the report", "Section 9", True),
        ("(j) Major factors taken into account", "Section 6", True),
        ("(k) Conclusion", "Section 8", True),
        ("(l) Caveats, limitations and disclaimers", "Section 10", True),
    ]
    L += ["## Annexure 3: Rule 8(3) checklist", "",
          "Companies (Registered Valuers and Valuation) Rules, 2017, rule 8(3): what the report must state.", "",
          "| Item | Where | Status |", "|---|---|---|"]
    L += [f"| {item} | {where} | {'Covered' if ok else 'To complete'} |" for item, where, ok in rule]
    L.append("")

    L += ["## Annexure 4: Approvals", ""]
    g1 = approvals.get("gate1")
    L.append(f"- Weights and assumptions: approved by {g1['by']} on {g1['at']}"
             + (" (weights changed from the defaults)" if g1.get("weights_changed") else "")
             if g1 else "- Weights and assumptions: awaiting the Registered Valuer's approval")
    g2 = approvals.get("gate2")
    L.append(f"- Final ratio and sign-off: {g2['by']} ({g2.get('reg_no') or TODO}) on {g2['at']}"
             if g2 else "- Final ratio and sign-off: awaiting the Registered Valuer")
    if advice:
        L += ["", "## Annexure 5: AI weight suggestions", "",
              "*Suggested by FinValue from each company's facts; the Registered Valuer decides the weights.*", "",
              advice_markdown(a, advice["a"]), "", advice_markdown(b, advice["b"])]
    if review:
        L += ["", "## Annexure 6: AI fairness review", "", review_markdown(a, b, review)]
    L += ["", f"*Generated {generated} by the FinValue.*"]
    return "\n".join(L) + "\n"


_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _words(n):
    """Number in words, up to 99,999 (ratios are small); larger numbers are given in figures."""
    if n >= 100000:
        return f"{n:,}"
    if n < 20:
        return _ONES[n].capitalize()
    if n < 100:
        return (_TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else "")).capitalize()
    if n < 1000:
        return f"{_ONES[n // 100]} hundred" .capitalize() + (" and " + _words(n % 100).lower() if n % 100 else "")
    return (_words(n // 1000) + " thousand" + (" " + _words(n % 1000).lower() if n % 1000 else "")).capitalize()
