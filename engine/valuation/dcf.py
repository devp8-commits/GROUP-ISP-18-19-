"""DCF valuation of one company (feature 001, specs/001-dcf-valuation/spec.md).

Pure arithmetic: no file access, no network, no language-model calls (FR-013).
"""

from decimal import Decimal, localcontext
from typing import Mapping, Union

from pydantic import ValidationError

from .errors import ValuationInputError
from .models import CompanyInput, DcfResult, StepRecord

# Plain names for the valuer, keyed by the model field name.
_FIELD_NAMES = {
    "discount_rate": "discount rate",
    "terminal_growth": "terminal growth rate",
    "share_count": "share count",
    "currency": "currency",
    "net_debt": "net debt",
    "free_cash_flow": "free cash flow",
    "terminal_value_override": "terminal value",
}


def _validate(data: Mapping) -> CompanyInput:
    """Validate raw input and raise ValuationInputError with a named input."""
    try:
        return CompanyInput.model_validate(dict(data))
    except ValidationError as exc:
        first = exc.errors()[0]
        field = str(first["loc"][0]) if first["loc"] else "input"
        name = _FIELD_NAMES.get(field, field.replace("_", " "))
        message = str(first["msg"]).removeprefix("Value error, ")
        raise ValuationInputError(name, message) from None


def _check_inputs(company: CompanyInput) -> None:
    """Cross-field rules, checked before any arithmetic (no division by zero)."""
    for year, value in enumerate(company.free_cash_flow, start=1):
        if value is None:
            raise ValuationInputError(
                f"free cash flow, year {year}",
                "this year's free cash flow is missing",
            )
    years = len(company.free_cash_flow)
    if years == 1 and company.terminal_value_override is None:
        raise ValuationInputError(
            "terminal value",
            "a single-year forecast needs the terminal value as an explicit input",
        )
    if company.terminal_value_override is None and (
        company.terminal_growth >= company.discount_rate
    ):
        raise ValuationInputError(
            "terminal growth rate",
            "must be below the discount rate, or the terminal value is undefined",
        )


def _source(company: CompanyInput, *keys: str) -> str:
    found = [company.sources[k] for k in keys if k in company.sources]
    return "; ".join(found) if found else "source not given"


def value_dcf(company: Union[CompanyInput, Mapping]) -> DcfResult:
    """Return the DCF value of one company, or raise ValuationInputError.

    Accepts raw input (a mapping) or an already-built CompanyInput.
    """
    if not isinstance(company, CompanyInput):
        company = _validate(company)
    _check_inputs(company)

    with localcontext() as ctx:
        ctx.prec = 28
        r = company.discount_rate
        g = company.terminal_growth
        fcf = [v for v in company.free_cash_flow]  # all present after _check_inputs
        steps: list[StepRecord] = []
        warnings: list[str] = []

        discounted: list[Decimal] = []
        for t, cash in enumerate(fcf, start=1):
            value = cash / (1 + r) ** t
            discounted.append(value)
            steps.append(StepRecord(
                step=f"Discounted free cash flow, year {t}",
                formula="FCF_t / (1 + r)^t",
                inputs={"FCF_t": cash, "r": r, "t": Decimal(t)},
                source=_source(company, "free cash flow", "discount rate"),
                result=value,
            ))
            if cash < 0:
                warnings.append(
                    f"Negative free cash flow in year {t}: the company is "
                    "loss-making in that year."
                )

        n = len(fcf)
        if company.terminal_value_override is not None:
            terminal = company.terminal_value_override
            steps.append(StepRecord(
                step="Terminal value (given as input)",
                formula="TV = input",
                inputs={"TV": terminal},
                source=_source(company, "terminal value"),
                result=terminal,
            ))
        else:
            terminal = fcf[-1] * (1 + g) / (r - g)
            steps.append(StepRecord(
                step="Terminal value",
                formula="TV = FCF_N x (1 + g) / (r - g)",
                inputs={"FCF_N": fcf[-1], "g": g, "r": r},
                source=_source(company, "free cash flow", "terminal growth", "discount rate"),
                result=terminal,
            ))

        discounted_terminal = terminal / (1 + r) ** n
        steps.append(StepRecord(
            step="Discounted terminal value",
            formula="TV / (1 + r)^N",
            inputs={"TV": terminal, "r": r, "N": Decimal(n)},
            source=_source(company, "discount rate"),
            result=discounted_terminal,
        ))

        enterprise = sum(discounted, Decimal(0)) + discounted_terminal
        steps.append(StepRecord(
            step="Enterprise value",
            formula="sum of discounted FCF + discounted TV",
            inputs={"sum_discounted_FCF": sum(discounted, Decimal(0)),
                    "discounted_TV": discounted_terminal},
            source="calculated",
            result=enterprise,
        ))

        equity = enterprise - company.net_debt
        steps.append(StepRecord(
            step="Equity value",
            formula="enterprise value - net debt",
            inputs={"enterprise_value": enterprise, "net_debt": company.net_debt},
            source=_source(company, "net debt"),
            result=equity,
        ))
        if equity < 0:
            warnings.append(
                "Negative equity value: the value per share is not meaningful "
                "for a share swap."
            )

        per_share = equity / company.share_count
        steps.append(StepRecord(
            step="Value per share",
            formula="equity value / share count",
            inputs={"equity_value": equity, "share_count": company.share_count},
            source=_source(company, "share count"),
            result=per_share,
        ))

    return DcfResult(
        discounted_fcf=discounted,
        terminal_value=terminal,
        discounted_terminal_value=discounted_terminal,
        enterprise_value=enterprise,
        equity_value=equity,
        value_per_share=per_share,
        steps=steps,
        warnings=warnings,
    )
