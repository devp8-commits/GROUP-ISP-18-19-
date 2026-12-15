"""Build the draft share exchange ratio report as text. Writes nothing itself."""
from datetime import date

from src.valuation import value_company
from src.swap_ratio import weighted_value, swap_ratio, consistency_checks

NAMES = {"market": "Market price", "comparables": "Comparable companies", "dcf": "DCF", "nav": "Net asset value"}


def build_report(a, b, peers, weights, generated=None):
    """Return the draft report for merging company b into company a.

    a, b: company input dicts; peers: list of peer multiples;
    weights: dict with "base" and "scenarios" weight sets;
    generated: date for the header (defaults to today).
    """
    generated = generated or date.today()
    va, vb = value_company(a, peers), value_company(b, peers)

    lines = [f"# Draft share exchange ratio report", "",
             f"*Generated {generated} from made-up data. Draft for review by a registered valuer; not a final opinion.*", "",
             f"Merger of **{b['name']}** ({b['role']}) into **{a['name']}** ({a['role']}). "
             f"Valuation date {a['valuation_date']}. Values per share in INR.", "",
             "## 1. Consistency checks", ""]
    issues = consistency_checks(a, b)
    lines += [f"- {i}" for i in issues] or ["- No issues found."]

    lines += ["", "## 2. Value per share by method", "",
              f"| Method | Base weight | {a['name']} | {b['name']} |", "|---|---|---|---|"]
    for m in NAMES:
        lines.append(f"| {NAMES[m]} | {weights['base'][m]:.0%} | {va[m][0]:.2f} | {vb[m][0]:.2f} |")
    wa, wb = weighted_value(va, weights["base"]), weighted_value(vb, weights["base"])
    r = swap_ratio(wa, wb)
    weight_sets = {"base": weights["base"], **weights["scenarios"]}
    ratios = {name: swap_ratio(weighted_value(va, w), weighted_value(vb, w)) for name, w in weight_sets.items()}
    low, high = min(ratios.values()), max(ratios.values())
    lines += [f"| **Weighted value** | 100% | **{wa:.2f}** | **{wb:.2f}** |", "",
              "## 3. Recommended swap ratio (base weights)", "",
              f"**{r * 10:.2f} equity shares of {a['name']} for every 10 equity shares of {b['name']}** "
              f"({wb:.2f} / {wa:.2f} = {r:.4f}).", "",
              f"Range across weight scenarios: {low * 10:.2f} to {high * 10:.2f} shares of {a['name']} per 10 of {b['name']}. "
              f"Recommended point (base weights): {r * 10:.2f}. The Registered Valuer chooses the final ratio.", "",
              "## 4. Sensitivity to method weights", "",
              "| Scenario | Weights (market / comps / DCF / NAV) | Shares of A per 10 of B |", "|---|---|---|"]
    for name, w in weight_sets.items():
        ws = " / ".join(f"{w[m]:.0%}" for m in NAMES)
        lines.append(f"| {name} | {ws} | {ratios[name] * 10:.2f} |")

    lines += ["", "## 5. Workings (every number traced to the input files)", ""]
    for c, v, src in ((a, va, "data/company_a.json"), (b, vb, "data/company_b.json")):
        lines += [f"### {c['name']} (source: {src}, peers: data/peers.csv)", ""]
        lines += [f"- **{NAMES[m]}:** {v[m][1]}" for m in NAMES]
        lines.append("")
    lines += ["## 6. Decisions left to the valuer", "",
              "- Final method weights and key assumptions (WACC, growth, forecasts)",
              "- Final swap ratio, sign-off, and board approval"]

    return "\n".join(lines) + "\n"
