# Implementation Plan: Swap Ratio from Four Methods

**Branch**: `feature/002-swap-ratio` | **Spec**: `specs/002-swap-ratio/spec.md` | **Tests**: `specs/002-swap-ratio/tests.md`

**Status**: Draft for team review. Implementation follows the approved spec.

## Approach

- `engine/valuation/methods.py`: market price, comparables and NAV. Each returns a value and calculation steps.
- `engine/valuation/swap_ratio.py`: weights check, weighted value per company, swap ratio, scenario table, consistency checks. It calls feature 001's `value_dcf` for the DCF value.
- Money and rates in `Decimal`. Errors use `ValuationInputError` from feature 001, so the valuer sees one error type.
- Tests in `tests/unit/test_swap_ratio.py`, one function per test ID, named `test_T0NN_...`.

## Constitution check

| Principle | How it is met |
|---|---|
| I. A person decides | Weights and the ratio are outputs; nothing is signed. |
| II. Code computes numbers | All arithmetic is in the engine; FR-025 is tested. |
| III. Spec first | Every FR has T-IDs in `tests.md`. |
| IV. Traceable evidence | Each step carries its formula, inputs and source. |
| V. Synthetic only | `SYNTH-` names only; decision 0003. |
| VI. Reviewable | Short functions; the hand calculation is in `tests.md`. |

## Build order

1. Write the synthetic data and tests T-016 to T-033; run them (all fail).
2. Write `methods.py`; T-016 to T-021 pass.
3. Write `swap_ratio.py`; T-022 to T-033 pass.
4. Run all tests (feature 001 and 002); run `check-spec-coverage`.
