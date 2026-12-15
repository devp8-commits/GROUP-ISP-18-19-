"""Swap ratio from four methods (feature 002, specs/002-swap-ratio/spec.md).

Pure arithmetic: no file access, no network, no language-model calls (FR-025).
The DCF value comes from feature 001 (FR-019), unchanged.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Mapping, Optional, Sequence

from pydantic import BaseModel

from .dcf import value_dcf
from .errors import ValuationInputError
from .methods import comparables_value, market_price_value, nav_value
from .models import StepRecord

METHODS = ("market", "comparables", "dcf", "nav")
RATE_GAP_WARNING = Decimal("0.005")  # 0.5 percentage points (FR-024)
RATIO_PLACES = Decimal("0.0001")
PER_10_PLACES = Decimal("0.01")


class CompanyValuationInput(BaseModel):
    """One company's inputs for the four methods. Units: INR crore; per-share values in INR."""

    name: str
    valuation_date: date
    currency: str
    share_count: Decimal
    net_profit: Decimal
    ebitda: Decimal
    net_debt: Decimal
    net_assets: Decimal
    prices: list[Optional[Decimal]]
    fcf: list[Optional[Decimal]]
    discount_rate: Decimal
    terminal_growth: Decimal
    source: str


class SwapResult(BaseModel):
    """Outcome of the swap ratio. Acquirer is the transferee; target merges into it."""

    acquirer: str
    target: str
    company_values: dict[str, dict[str, Decimal]]
    weighted_value: dict[str, Decimal]
    scenarios: dict[str, dict[str, Any]]
    warnings: list[str]
    steps: list[StepRecord]


def _dcf_mapping(c: CompanyValuationInput) -> dict:
    return {
        "company_name": c.name,
        "currency": c.currency,
        "valuation_date": c.valuation_date,
        "free_cash_flow": c.fcf,
        "discount_rate": c.discount_rate,
        "terminal_growth": c.terminal_growth,
        "net_debt": c.net_debt,
        "share_count": c.share_count,
        "sources": {"free cash flow": c.source, "net debt": c.source},
    }


def check_weights(weights: Mapping[str, Mapping[str, Decimal]]) -> None:
    """Each scenario has all four methods, none negative, summing to exactly 1 (FR-021)."""
    for scenario, w in weights.items():
        if set(w) != set(METHODS):
            raise ValuationInputError(
                "method weights",
                f"scenario '{scenario}' must give a weight for each of {', '.join(METHODS)}",
            )
        if any(value < 0 for value in w.values()):
            raise ValuationInputError(
                "method weights", f"scenario '{scenario}' has a negative weight"
            )
        if sum(w.values(), Decimal(0)) != 1:
            raise ValuationInputError(
                "method weights",
                f"scenario '{scenario}' must add to exactly 100%, "
                f"got {sum(w.values(), Decimal(0)) * 100}%",
            )


def value_company(
    c: CompanyValuationInput, peers: Sequence[Mapping]
) -> tuple[dict[str, Decimal], list[StepRecord]]:
    """Value per share by method for one company (FR-016 to FR-019)."""
    market, market_steps = market_price_value(c.prices, c.name)
    comps, comp_steps = comparables_value(
        c.net_profit, c.ebitda, c.net_debt, c.share_count, peers, company=c.name
    )
    nav, nav_steps = nav_value(c.net_assets, c.share_count, company=c.name)
    dcf = value_dcf(_dcf_mapping(c))
    values = {
        "market": market,
        "comparables": comps,
        "dcf": dcf.value_per_share,
        "nav": nav,
    }
    return values, market_steps + comp_steps + nav_steps + dcf.steps


def swap_ratio(
    acquirer: CompanyValuationInput,
    target: CompanyValuationInput,
    peers: Sequence[Mapping],
    weights: Mapping[str, Mapping[str, Decimal]],
) -> SwapResult:
    """Swap ratio for each weight scenario, with consistency checks (FR-022 to FR-024)."""
    # FR-024: stop on mismatches that make the two values incomparable.
    if acquirer.valuation_date != target.valuation_date:
        raise ValuationInputError(
            "valuation date",
            f"{acquirer.name} is {acquirer.valuation_date}, "
            f"{target.name} is {target.valuation_date}; they must match",
        )
    for c in (acquirer, target):
        if c.currency != "INR":
            raise ValuationInputError("currency", f"{c.name} is {c.currency}; only INR is supported")

    check_weights(weights)

    # FR-024: warn on assumption gaps, but still return the result.
    warnings: list[str] = []
    gap = abs(acquirer.discount_rate - target.discount_rate)
    if gap > RATE_GAP_WARNING:
        warnings.append(
            f"discount rates differ by {gap * 100:.2f} percentage points "
            f"({acquirer.name} {acquirer.discount_rate}, {target.name} {target.discount_rate}); "
            "check that both valuations use consistent assumptions"
        )
    if acquirer.terminal_growth != target.terminal_growth:
        warnings.append(
            f"terminal growth differs ({acquirer.name} {acquirer.terminal_growth}, "
            f"{target.name} {target.terminal_growth}); check the assumptions"
        )

    values_a, steps_a = value_company(acquirer, peers)
    values_t, steps_t = value_company(target, peers)
    company_values = {acquirer.name: values_a, target.name: values_t}

    scenarios: dict[str, dict[str, Any]] = {}
    weighted: dict[str, Decimal] = {}
    for scenario, w in weights.items():
        value_a = sum((w[m] * values_a[m] for m in METHODS), Decimal(0))
        value_t = sum((w[m] * values_t[m] for m in METHODS), Decimal(0))
        ratio_exact = value_t / value_a
        scenarios[scenario] = {
            "weights": dict(w),
            "value_acquirer": value_a,
            "value_target": value_t,
            "ratio": ratio_exact.quantize(RATIO_PLACES, rounding=ROUND_HALF_UP),
            "ratio_per_10": (ratio_exact * 10).quantize(PER_10_PLACES, rounding=ROUND_HALF_UP),
        }
        if scenario == "base":
            weighted = {acquirer.name: value_a, target.name: value_t}

    base = scenarios.get("base")
    steps = steps_a + steps_t
    if base is not None:
        steps.append(
            StepRecord(
                step="Swap ratio (base weights)",
                formula="weighted value of target / weighted value of acquirer",
                inputs={"target value": base["value_target"], "acquirer value": base["value_acquirer"]},
                source="calculated from the method values above",
                result=base["ratio"],
            )
        )
    return SwapResult(
        acquirer=acquirer.name,
        target=target.name,
        company_values=company_values,
        weighted_value=weighted,
        scenarios=scenarios,
        warnings=warnings,
        steps=steps,
    )
