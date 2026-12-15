"""Run the swap-ratio valuation and write a draft report.

Usage: python main.py
"""
import json

from src.report import build_report
from src.swap_ratio import swap_ratio, weighted_value
from src.valuation import load_peers, value_company

REPORT_PATH = "reports/swap_ratio_report.md"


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

    va, vb = value_company(a, peers), value_company(b, peers)
    r = swap_ratio(weighted_value(va, weights["base"]), weighted_value(vb, weights["base"]))
    print(f"Swap ratio: {r * 10:.2f} shares of {a['name']} per 10 shares of {b['name']}")
    print(f"Report written to {REPORT_PATH}")


if __name__ == "__main__":
    main()
