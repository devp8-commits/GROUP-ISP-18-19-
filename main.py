"""Run the valuation on the sample files in data/ and write the draft reports.

Usage: python main.py          (for uploading your own files, use: python app.py)
"""
import json

from src.report import base_ratio, build_report, per_ten
from src.valuer_report import build_valuer_report
from src.weight_advisor import suggest_pair
from src.fairness_review import review
from src.valuation import load_peers

REPORT_PATH = "reports/swap_ratio_report.md"
VALUER_REPORT_PATH = "reports/share_exchange_ratio_report.md"


def load(path):
    with open(path) as f:
        return json.load(f)


def main():
    a, b = load("data/company_a.json"), load("data/company_b.json")
    peers = load_peers("data/peers.csv")
    weights = load("data/weights.json")

    text = build_report(a, b, peers, weights)
    with open(REPORT_PATH, "w") as f:
        f.write(text)

    with open(VALUER_REPORT_PATH, "w") as f:
        advice = suggest_pair(a, b, peers)
        cw = {"a": advice["a"]["weights"], "b": advice["b"]["weights"]}
        f.write(build_valuer_report(a, b, peers, weights, company_weights=cw, advice=advice,
                                    review=review(a, b, peers, cw["a"], cw["b"], advice)))

    r = base_ratio(a, b, peers, weights)
    print(f"Share exchange ratio: {per_ten(r):.2f} shares of {a['name']} per 10 shares of {b['name']}")
    print(f"Workings report written to {REPORT_PATH}")
    print(f"Valuer-format draft written to {VALUER_REPORT_PATH}")


if __name__ == "__main__":
    main()
