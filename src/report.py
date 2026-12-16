"""Build the draft share exchange ratio report as text. Writes nothing itself."""
from datetime import date

from src.valuation import value_company
from src.swap_ratio import weighted_value, swap_ratio, consistency_checks

NAMES = {"market": "Market price (VWAP)", "ccm": "Comparable companies (EV/EBITDA)", "dcf": "DCF",
         "ecv": "Earnings capitalisation value", "nav": "Net asset value"}


def fmt(value):
    return "n/a" if value is None else f"{value:.2f}"


def face(c):
    return f"₹{c['face_value']:g}"


def per_ten(ratio):
    """Scale a share exchange ratio to 'shares of A per 10 shares of B'."""
    return ratio * 10


def base_ratio(a, b, peers, weights):
    """Share exchange ratio at base weights, unscaled (shares of A per share of B)."""
    va, vb = value_company(a, peers), value_company(b, peers)
    return swap_ratio(weighted_value(va, weights["base"]), weighted_value(vb, weights["base"]))


def build_report(a, b, peers, weights, generated=None, data_note="made-up data"):
    """Return the draft report for merging company b into company a.

    a, b: company input dicts; peers: list of peer multiples;
    weights: dict with "base" and "scenarios" weight sets;
    generated: date for the header (defaults to today);
    data_note: where the inputs came from, for the header.
    """
    generated = generated or date.today()
    va, vb = value_company(a, peers), value_company(b, peers)

    lines = [f"# Draft share exchange ratio report", "",
             f"*Generated {generated} from {data_note}. Draft for review by a Registered Valuer; not a final opinion.*", "",
             f"Merger of **{b['name']}** ({b['role']}) into **{a['name']}** ({a['role']}). "
             f"Valuation date {a['valuation_date']}. Values per share in INR.", "",
             "## 1. Consistency checks", ""]
    issues = consistency_checks(a, b)
    lines += [f"- {i}" for i in issues] or ["- No issues found."]

    lines += ["", "## 2. Value per share by method", "",
              f"| Method | Base weight | {a['name']} | {b['name']} |", "|---|---|---|---|"]
    for m in NAMES:
        lines.append(f"| {NAMES[m]} | {weights['base'][m]:.0%} | {fmt(va[m][0])} | {fmt(vb[m][0])} |")
    wa, wb = weighted_value(va, weights["base"]), weighted_value(vb, weights["base"])
    r = swap_ratio(wa, wb)
    weight_sets = {"base": weights["base"], **weights["scenarios"]}
    ratios = {name: swap_ratio(weighted_value(va, w), weighted_value(vb, w)) for name, w in weight_sets.items()}
    low, high = min(ratios.values()), max(ratios.values())
    lines += [f"| **Weighted value** | 100% | **{wa:.2f}** | **{wb:.2f}** |", "",
              "## 3. Recommended share exchange ratio (base weights)", "",
              f"**{per_ten(r):.2f} equity shares of {a['name']} of {face(a)} each fully paid up for every 10 equity shares "
              f"of {b['name']} of {face(b)} each fully paid up** "
              f"({wb:.2f} / {wa:.2f} = {r:.4f}).", "",
              f"Range across weight scenarios: {per_ten(low):.2f} to {per_ten(high):.2f} shares of {a['name']} per 10 of {b['name']}. "
              f"Recommended point (base weights): {per_ten(r):.2f}. The Registered Valuer chooses the final ratio.", "",
              "## 4. Sensitivity to method weights", "",
              "| Scenario | Weights (market / CCM / DCF / ECV / NAV) | Shares of A per 10 of B |", "|---|---|---|"]
    for name, w in weight_sets.items():
        ws = " / ".join(f"{w[m]:.0%}" for m in NAMES)
        lines.append(f"| {name} | {ws} | {per_ten(ratios[name]):.2f} |")
    lines += ["", "The asset approach (NAV) has nil weight: the companies merge as going concerns, so the "
              "operating business is valued on earnings and market evidence, not on break-up assets.", ""]

    lines += ["", "## 5. Workings (every number traced to the input files)", ""]
    for c, v, src in ((a, va, "data/company_a.json"), (b, vb, "data/company_b.json")):
        lines += [f"### {c['name']} (source: {src}, peers: data/peers.csv)", ""]
        lines += [f"- **{NAMES[m]}:** {v[m][1]}" for m in NAMES]
        lines.append("")
    lines += ["## 6. Decisions left to the valuer", "",
              "- Final method weights and key assumptions (WACC, growth, forecasts, normalisation adjustments)",
              "- Final share exchange ratio, sign-off, and board approval"]

    return "\n".join(lines) + "\n"
