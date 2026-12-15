"""Run the swap-ratio valuation and write a draft report.

Usage: python main.py
"""
import json
from datetime import date

from src.valuation import load_peers, value_company
from src.swap_ratio import weighted_value, swap_ratio, consistency_checks

NAMES = {"market": "Market price", "comparables": "Comparable companies", "dcf": "DCF", "nav": "Net asset value"}


def load(path):
    with open(path) as f:
        return json.load(f)


def main():
    a, b = load("data/company_a.json"), load("data/company_b.json")
    peers = load_peers("data/peers.csv")
    weights = load("data/weights.json")
    va, vb = value_company(a, peers), value_company(b, peers)

    lines = [f"# Draft share exchange ratio report", "",
             f"*Generated {date.today()} from made-up data. Draft for review by a registered valuer; not a final opinion.*", "",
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
    lines += [f"| **Weighted value** | 100% | **{wa:.2f}** | **{wb:.2f}** |", "",
              "## 3. Recommended swap ratio (base weights)", "",
              f"**{r * 10:.2f} equity shares of {a['name']} for every 10 equity shares of {b['name']}** "
              f"({wb:.2f} / {wa:.2f} = {r:.4f}).", "",
              "## 4. Sensitivity to method weights", "",
              "| Scenario | Weights (market / comps / DCF / NAV) | Shares of A per 10 of B |", "|---|---|---|"]
    for name, w in {"base": weights["base"], **weights["scenarios"]}.items():
        sr = swap_ratio(weighted_value(va, w), weighted_value(vb, w))
        ws = " / ".join(f"{w[m]:.0%}" for m in NAMES)
        lines.append(f"| {name} | {ws} | {sr * 10:.2f} |")

    lines += ["", "## 5. Workings (every number traced to the input files)", ""]
    for c, v, src in ((a, va, "data/company_a.json"), (b, vb, "data/company_b.json")):
        lines += [f"### {c['name']} (source: {src}, peers: data/peers.csv)", ""]
        lines += [f"- **{NAMES[m]}:** {v[m][1]}" for m in NAMES]
        lines.append("")
    lines += ["## 6. Decisions left to the valuer", "",
              "- Final method weights and key assumptions (WACC, growth, forecasts)",
              "- Final swap ratio, sign-off, and board approval"]

    with open("reports/swap_ratio_report.md", "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Swap ratio: {r * 10:.2f} shares of {a['name']} per 10 shares of {b['name']}")
    print("Report written to reports/swap_ratio_report.md")


if __name__ == "__main__":
    main()
