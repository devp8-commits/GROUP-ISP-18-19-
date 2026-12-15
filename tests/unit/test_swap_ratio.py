"""Tests for feature 002 (specs/002-swap-ratio). One function per test ID T-016 to T-033."""

import pathlib

import pytest
from decimal import Decimal as D

from engine.valuation.errors import ValuationInputError
from engine.valuation import methods, swap_ratio
from tests.data import synth_ab

TOL = 0.01


def _pair():
    return synth_ab.acquirer(), synth_ab.target()


def _run(acq=None, tgt=None, weights=None, peers=None):
    a, t = _pair()
    return swap_ratio.swap_ratio(
        swap_ratio.CompanyValuationInput.model_validate(acq or a),
        swap_ratio.CompanyValuationInput.model_validate(tgt or t),
        peers or synth_ab.peers(),
        weights or synth_ab.weights(),
    )


# ---- FR-016 market price ----

def test_T016_market_price_average():
    value, _ = methods.market_price_value(synth_ab.acquirer()["prices"], "SYNTH-ACQUIRER")
    assert float(value) == pytest.approx(420.00, abs=TOL)


def test_T017_market_price_needs_60_prices():
    prices = synth_ab.acquirer()["prices"][:59]
    with pytest.raises(ValuationInputError) as err:
        methods.market_price_value(prices, "SYNTH-ACQUIRER")
    assert "share price series" in err.value.input_name


def test_T018_market_price_must_be_positive():
    prices = synth_ab.acquirer()["prices"]
    prices[11] = prices[11] * 0
    with pytest.raises(ValuationInputError) as err:
        methods.market_price_value(prices, "SYNTH-ACQUIRER")
    assert err.value.input_name == "share price, day 12"


# ---- FR-017 comparables ----

def test_T019_comparables_value():
    a = synth_ab.acquirer()
    value, steps = methods.comparables_value(
        a["net_profit"], a["ebitda"], a["net_debt"], a["share_count"], synth_ab.peers()
    )
    assert float(value) == pytest.approx(479.40, abs=TOL)
    assert len(steps) >= 2


def test_T020_comparables_needs_three_peers():
    with pytest.raises(ValuationInputError) as err:
        methods.comparables_value(
            synth_ab.acquirer()["net_profit"], synth_ab.acquirer()["ebitda"],
            synth_ab.acquirer()["net_debt"], synth_ab.acquirer()["share_count"],
            synth_ab.peers()[:2],
        )
    assert "peers" in err.value.input_name


# ---- FR-018 NAV ----

def test_T021_nav_value():
    a = synth_ab.acquirer()
    value, _ = methods.nav_value(a["net_assets"], a["share_count"])
    assert float(value) == pytest.approx(220.00, abs=TOL)


# ---- FR-019 DCF from feature 001 ----

def test_T022_dcf_values_per_share():
    result = _run()
    assert float(result.company_values["SYNTH-ACQUIRER"]["dcf"]) == pytest.approx(592.19, abs=TOL)
    assert float(result.company_values["SYNTH-TARGET"]["dcf"]) == pytest.approx(385.92, abs=TOL)


def test_T031_missing_fcf_year_names_the_input():
    _, tgt = _pair()
    tgt["fcf"][2] = None
    with pytest.raises(ValuationInputError) as err:
        _run(tgt=tgt)
    assert err.value.input_name == "free cash flow, year 3"


# ---- FR-020 weighted value ----

def test_T023_weighted_values_base():
    result = _run()
    assert float(result.weighted_value["SYNTH-ACQUIRER"]) == pytest.approx(480.75, abs=TOL)
    assert float(result.weighted_value["SYNTH-TARGET"]) == pytest.approx(335.42, abs=TOL)


# ---- FR-021 weights ----

def test_T024_weights_must_sum_to_one():
    w = synth_ab.weights()
    w["base"] = {"market": D("0.30"), "comparables": D("0.20"), "dcf": D("0.39"), "nav": D("0.10")}
    with pytest.raises(ValuationInputError) as err:
        _run(weights=w)
    assert err.value.input_name == "method weights"


def test_T025_weights_must_not_be_negative():
    w = synth_ab.weights()
    w["base"] = {"market": D("0.30"), "comparables": D("-0.20"), "dcf": D("1.10"), "nav": D("0.00")}
    with pytest.raises(ValuationInputError) as err:
        _run(weights=w)
    assert err.value.input_name == "method weights"


# ---- FR-022 swap ratio ----

def test_T026_base_swap_ratio():
    result = _run()
    assert float(result.scenarios["base"]["ratio"]) == pytest.approx(0.6977, abs=0.0001)


def test_T033_ratio_per_10_target_shares():
    result = _run()
    assert float(result.scenarios["base"]["ratio_per_10"]) == pytest.approx(6.98, abs=0.005)


# ---- FR-023 sensitivity ----

def test_T027_scenario_ratios():
    result = _run()
    expected = {"base": 0.6977, "equal": 0.7193, "market_heavy": 0.7175, "dcf_heavy": 0.6815}
    for name, ratio in expected.items():
        assert float(result.scenarios[name]["ratio"]) == pytest.approx(ratio, abs=0.0001), name


# ---- FR-024 consistency ----

def test_T028_discount_rate_gap_is_a_warning():
    result = _run()
    assert any("0.12" in w and "0.13" in w for w in result.warnings)


def test_T029_valuation_dates_must_match():
    _, tgt = _pair()
    tgt["valuation_date"] = "2027-03-31"
    with pytest.raises(ValuationInputError) as err:
        _run(tgt=tgt)
    assert err.value.input_name == "valuation date"


def test_T030_currency_must_be_inr():
    _, tgt = _pair()
    tgt["currency"] = "USD"
    with pytest.raises(ValuationInputError) as err:
        _run(tgt=tgt)
    assert err.value.input_name == "currency"


# ---- FR-025 structural ----

def test_T032_no_language_model_in_engine():
    root = pathlib.Path(__file__).resolve().parents[2] / "engine" / "valuation"
    banned = ("anthropic", "openai", "langchain", "litellm", "transformers")
    for path in root.glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        for word in banned:
            assert word not in text, f"{path.name} mentions {word}"
