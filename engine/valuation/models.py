"""Input and output models for the DCF valuation (feature 001).

Money and rates are Decimal, never float, so results are reproducible by hand.
"""

from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class CompanyInput(BaseModel):
    """One company's inputs. Units: INR crore; share count in crore shares."""

    company_name: str
    currency: str
    valuation_date: date
    # Position i holds the free cash flow for year i+1. None marks a missing year.
    free_cash_flow: list[Optional[Decimal]] = Field(min_length=1, max_length=10)
    discount_rate: Decimal
    terminal_growth: Decimal
    net_debt: Decimal
    share_count: Decimal
    terminal_value_override: Optional[Decimal] = None
    # Source reference per input name, shown in the calculation steps.
    sources: dict[str, str] = Field(default_factory=dict)

    @field_validator("currency")
    @classmethod
    def only_inr(cls, value: str) -> str:
        if value != "INR":
            raise ValueError("only INR is supported in this feature")
        return value

    @field_validator("discount_rate")
    @classmethod
    def discount_rate_is_decimal(cls, value: Decimal) -> Decimal:
        if not (0 < value < 1):
            raise ValueError("must be a decimal, for example 0.12 for 12%")
        return value

    @field_validator("terminal_growth")
    @classmethod
    def terminal_growth_is_decimal(cls, value: Decimal) -> Decimal:
        if not (-1 < value < 1):
            raise ValueError("must be a decimal, for example 0.05 for 5%")
        return value

    @field_validator("share_count")
    @classmethod
    def share_count_positive(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("must be greater than zero")
        return value


class StepRecord(BaseModel):
    """One calculation step, shown to the valuer (FR-011)."""

    step: str
    formula: str
    inputs: dict[str, Decimal]
    source: str
    result: Decimal


class DcfResult(BaseModel):
    """The DCF outcome. Warnings do not stop the calculation (FR-014)."""

    discounted_fcf: list[Decimal]
    terminal_value: Decimal
    discounted_terminal_value: Decimal
    enterprise_value: Decimal
    equity_value: Decimal
    value_per_share: Decimal
    steps: list[StepRecord]
    warnings: list[str]
