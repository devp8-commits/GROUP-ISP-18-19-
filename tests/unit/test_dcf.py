"""Tests for feature 001: DCF valuation of one company.

One test function per test ID in specs/001-dcf-valuation/tests.md.
Expected values are hand-checkable; see tests.md for the formulas.
"""

import re
from decimal import Decimal as D
from pathlib import Path

import pytest

from engine.valuation.dcf import value_dcf
from engine.valuation.errors import ValuationInputError
from tests.data.synth_a import synth_a

CENT = D("0.01")  # tolerance from the spec: Rs 0.01


def close(actual: D, expected: str, tol: D = CENT) -> bool:
    return abs(actual - D(expected)) <= tol


def with_changes(**changes) -> dict:
    data = synth_a()
    data.update(changes)
    return data


def test_T001_dcf_ev_and_value_per_share_for_synth_a():
    result = value_dcf(synth_a())
    assert close(result.enterprise_value, "1676.92")
    assert close(result.value_per_share, "147.69")


def test_T002_equity_value_is_ev_minus_net_debt():
    result = value_dcf(with_changes(net_debt=D("300")))
    assert close(result.equity_value, "1376.92")


def test_T003_terminal_growth_not_below_discount_rate_is_refused():
    with pytest.raises(ValuationInputError) as err:
        value_dcf(with_changes(terminal_growth=D("0.12")))
    assert err.value.input_name == "terminal growth rate"


def test_T004_missing_forecast_year_is_refused_and_named():
    data = synth_a()
    data["free_cash_flow"][2] = None  # year 3 missing
    with pytest.raises(ValuationInputError) as err:
        value_dcf(data)
    assert err.value.input_name == "free cash flow, year 3"


def test_T005_zero_share_count_is_refused():
    with pytest.raises(ValuationInputError) as err:
        value_dcf(with_changes(share_count=D("0")))
    assert err.value.input_name == "share count"


def test_T006_non_inr_currency_is_refused():
    with pytest.raises(ValuationInputError) as err:
        value_dcf(with_changes(currency="USD"))
    assert err.value.input_name == "currency"


def test_T007_whole_number_rate_is_refused_asking_for_decimal():
    with pytest.raises(ValuationInputError) as err:
        value_dcf(with_changes(discount_rate=D("12")))
    assert err.value.input_name == "discount rate"
    assert "decimal" in err.value.message.lower()


def test_T008_every_step_shows_formula_inputs_and_source():
    result = value_dcf(synth_a())
    assert result.steps, "no calculation steps returned"
    for step in result.steps:
        assert step.formula
        assert step.inputs
        assert step.source
    names = " ".join(step.step for step in result.steps)
    assert "terminal value" in names.lower()
    assert "enterprise value" in names.lower()


def test_T009_engine_makes_no_language_model_calls():
    forbidden = re.compile(
        r"^\s*(import|from)\s+(anthropic|openai|google\.generativeai|langchain|"
        r"transformers|llama_cpp|mistralai|cohere)\b",
        re.MULTILINE,
    )
    root = Path(__file__).resolve().parents[2] / "engine"
    offenders = [
        str(path)
        for path in root.rglob("*.py")
        if forbidden.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_T010_negative_forecast_year_gives_warning_and_result():
    data = synth_a()
    data["free_cash_flow"][1] = D("-20")
    result = value_dcf(data)
    assert result.enterprise_value is not None
    assert any("negative free cash flow" in w.lower() for w in result.warnings)


def test_T011_negative_equity_gives_warning_and_result():
    result = value_dcf(with_changes(net_debt=D("2000")))
    assert result.equity_value < 0
    assert any("negative equity" in w.lower() for w in result.warnings)


def test_T012_single_year_with_explicit_terminal_value_is_accepted():
    data = with_changes(
        free_cash_flow=[D("100")],
        terminal_value_override=D("1000"),
    )
    result = value_dcf(data)
    assert close(result.enterprise_value, "982.14")


def test_T013_single_year_without_terminal_value_is_refused():
    with pytest.raises(ValuationInputError) as err:
        value_dcf(with_changes(free_cash_flow=[D("100")]))
    assert err.value.input_name == "terminal value"


def test_T014_higher_discount_rate_gives_lower_value_per_share():
    base = value_dcf(synth_a()).value_per_share
    higher = value_dcf(with_changes(discount_rate=D("0.14"))).value_per_share
    assert higher < base


def test_T015_eleven_years_of_forecast_is_refused():
    data = with_changes(free_cash_flow=[D("100")] * 11)
    with pytest.raises(ValuationInputError) as err:
        value_dcf(data)
    assert err.value.input_name == "free cash flow"
