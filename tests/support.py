"""Shared helpers for the test modules. Imported as `support` by discover from tests/."""
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.report import build_report  # noqa: E402
from src.valuation import load_peers  # noqa: E402

REPORT_DATE = date(2026, 12, 15)


def load(name):
    with open(os.path.join(ROOT, "data", name)) as f:
        return json.load(f)


def load_pair():
    return load("company_a.json"), load("company_b.json")


def load_inputs():
    """Return (peers, weights) for the sample data."""
    return load_peers(os.path.join(ROOT, "data", "peers.csv")), load("weights.json")


def sample_report(a=None, b=None):
    """Report text for the sample companies, with the header date pinned."""
    peers, weights = load_inputs()
    a0, b0 = load_pair()
    return build_report(a or a0, b or b0, peers, weights, generated=REPORT_DATE)
