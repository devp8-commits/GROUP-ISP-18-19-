"""Market price, comparable-companies and net-asset methods (feature 002).

Specification: specs/002-swap-ratio/spec.md (FR-016 to FR-018).
Pure arithmetic: no file access, no network, no language-model calls (FR-025).
"""

from decimal import Decimal
from typing import Mapping, Optional, Sequence

from .errors import ValuationInputError
from .models import StepRecord

PRICE_DAYS = 60
MIN_PEERS = 3


def market_price_value(
    prices: Sequence[Optional[Decimal]], company: str
) -> tuple[Decimal, list[StepRecord]]:
    """Average of exactly 60 positive daily closing prices (FR-016)."""
    if len(prices) != PRICE_DAYS:
        raise ValuationInputError(
            "share price series",
            f"needs exactly {PRICE_DAYS} daily closing prices, got {len(prices)}",
        )
    for day, price in enumerate(prices, start=1):
        name = f"share price, day {day}"
        if price is None:
            raise ValuationInputError(name, "this day's closing price is missing")
        if price <= 0:
            raise ValuationInputError(name, "must be greater than zero")
    total = sum(prices, Decimal(0))
    value = total / Decimal(PRICE_DAYS)
    step = StepRecord(
        step=f"{company}: market price",
        formula="sum of 60 daily closing prices / 60",
        inputs={"sum of prices": total, "number of days": Decimal(PRICE_DAYS)},
        source=f"{company} share price series",
        result=value,
    )
    return value, [step]


def _median(values: list[Decimal]) -> Decimal:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / Decimal(2)


def comparables_value(
    net_profit: Decimal,
    ebitda: Decimal,
    net_debt: Decimal,
    share_count: Decimal,
    peers: Sequence[Mapping],
    company: str = "company",
) -> tuple[Decimal, list[StepRecord]]:
    """Average of the P/E value and the EV/EBITDA value per share (FR-017)."""
    if len(peers) < MIN_PEERS:
        raise ValuationInputError(
            "peers", f"needs at least {MIN_PEERS} peers, got {len(peers)}"
        )
    for peer in peers:
        for key, label in (("pe", "P/E"), ("ev_ebitda", "EV/EBITDA")):
            multiple = peer.get(key)
            if multiple is None or multiple <= 0:
                raise ValuationInputError(
                    f"peer {label}, {peer.get('name', 'unnamed peer')}",
                    "must be greater than zero",
                )
    if share_count <= 0:
        raise ValuationInputError("share count", "must be greater than zero")

    median_pe = _median([p["pe"] for p in peers])
    median_ev = _median([p["ev_ebitda"] for p in peers])
    pe_value = median_pe * net_profit / share_count
    ev_value = (median_ev * ebitda - net_debt) / share_count
    value = (pe_value + ev_value) / Decimal(2)
    steps = [
        StepRecord(
            step=f"{company}: comparables, P/E",
            formula="median peer P/E x net profit / share count",
            inputs={"median P/E": median_pe, "net profit": net_profit, "share count": share_count},
            source="peer multiples (synthetic); company financials",
            result=pe_value,
        ),
        StepRecord(
            step=f"{company}: comparables, EV/EBITDA",
            formula="(median peer EV/EBITDA x EBITDA - net debt) / share count",
            inputs={"median EV/EBITDA": median_ev, "EBITDA": ebitda,
                    "net debt": net_debt, "share count": share_count},
            source="peer multiples (synthetic); company financials",
            result=ev_value,
        ),
        StepRecord(
            step=f"{company}: comparables, average",
            formula="(P/E value + EV/EBITDA value) / 2",
            inputs={"P/E value": pe_value, "EV/EBITDA value": ev_value},
            source="calculated",
            result=value,
        ),
    ]
    return value, steps


def nav_value(
    net_assets: Decimal, share_count: Decimal, company: str = "company"
) -> tuple[Decimal, list[StepRecord]]:
    """Net assets per share (FR-018)."""
    if share_count <= 0:
        raise ValuationInputError("share count", "must be greater than zero")
    value = net_assets / share_count
    step = StepRecord(
        step=f"{company}: net asset value",
        formula="net assets / share count",
        inputs={"net assets": net_assets, "share count": share_count},
        source=f"{company} balance sheet (synthetic)",
        result=value,
    )
    return value, [step]
