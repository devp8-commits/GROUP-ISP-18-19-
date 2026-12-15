"""Run the swap-ratio valuation and write a draft report.

Usage: python main.py
"""
import json

from src.report import base_ratio, build_report, per_ten
from src.valuation import load_peers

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

    r = base_ratio(a, b, peers, weights)
    print(f"Share exchange ratio: {per_ten(r):.2f} shares of {a['name']} per 10 shares of {b['name']}")
    print(f"Report written to {REPORT_PATH}")


if __name__ == "__main__":
    main()
