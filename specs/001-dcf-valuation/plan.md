# Implementation Plan: DCF Valuation of One Company

**Branch**: `feature/001-dcf-valuation` | **Date**: 2026-12-15 | **Spec**: `specs/001-dcf-valuation/spec.md`

**Input**: Feature specification from `specs/001-dcf-valuation/spec.md`; test cases in `specs/001-dcf-valuation/tests.md`.

**Status**: Draft for team review. Not yet approved. Implementation starts only after the spec and this plan are approved (constitution principle III).

## Summary

Build a pure Python function that takes one company's forecast free cash flow, discount rate, terminal growth rate, net debt and share count, and returns enterprise value, equity value and value per share. Every step is returned with its formula, its inputs and their source. Invalid or missing inputs stop the calculation with a named error and return no value. No language model is used anywhere in the calculation (FR-013). The approach is test-first: the nine test cases in `tests.md` are written and seen to fail before any calculation code is written.

## Technical Context

**Language/Version**: Python 3.11 or later (the course installs Python on each laptop; the sandbox runs 3.13, which is compatible).

**Primary Dependencies**: Pydantic 2 (input and output models with validation, as the course stack requires); pytest (tests). Standard library `decimal` for arithmetic. No numerical or AI libraries.

**Storage**: None in this feature. Inputs are passed in as values; the synthetic SYNTH-A data is stored as a plain Python constant in the test folder.

**Testing**: pytest. Each test ID (T-001 to T-009) is one test function, named after its ID, so a failing test names the requirement it proves.

**Target Platform**: Any laptop running Python (Windows, Mac). Later, the same function is exposed through FastAPI (session 9) and deployed (session 10).

**Project Type**: Library with a test suite (the engine). The user interface and API are later features.

**Performance Goals**: One valuation in under one second (SC-003). Easily met; not measured further in this feature.

**Constraints**:
- Money and rates use `Decimal`, not `float`, so rounding does not change results at the Rs 0.01 tolerance (spec assumption on precision).
- Only INR accepted (FR-012); years 1 to 10 (FR-001).
- Rates are decimals; whole-number rates are rejected (FR-010).
- No network calls, no file reads, no model calls (FR-013).

**Scale/Scope**: One function family, about 150 lines of code and about 200 lines of tests, for one company at a time.

## Constitution Check

*Checked against `.specify/memory/constitution.md` v1.0.0 before Phase 0 and again after design.*

| Principle | How this plan meets it | Status |
|---|---|---|
| I. A person decides and signs | The feature computes values only; it signs nothing and makes no decision. | Pass |
| II. Code computes numbers; the agent explains | All arithmetic is in `engine/valuation/dcf.py`; no model call in the engine (tested by T-009). | Pass |
| III. Spec first, test proven | Spec and tests written first; each FR has a T-ID; tests are written and seen failing before code. | Pass (pending approval of spec) |
| IV. Traceable evidence | Each calculation step carries its inputs and a source reference; missing input stops the run. | Pass |
| V. Synthetic and public data only | Only SYNTH-A is used; no keys, no real data. | Pass |
| VI. Reviewable by its authors | Small pure functions, short docstrings, step-by-step output a teammate can reproduce by hand (SC-004). | Pass |

Technology stack check: Python, Pydantic and pytest are in the course stack (constitution "Technology Stack"). No deviation, so no complexity justification is needed.

## Design

### Research decisions (Phase 0)

| Question | Decision | Reason |
|---|---|---|
| Number type | `Decimal` with 28-digit precision | Avoids binary rounding; reproducible by hand. |
| Discounting convention | End-of-year, as in spec assumptions | Simplest convention to check by hand; mid-year is out of scope. |
| Terminal value | Gordon growth on final-year FCF: FCF_N × (1 + g) / (r − g) | Standard; stated in the spec (FR-003). |
| Validation style | Pydantic model validates types and ranges; a separate check raises a named error for cross-field rules (g < r, share count > 0) | Pydantic handles shape; cross-field rules need explicit messages that name the input. |
| Error type | One `ValuationInputError` exception carrying the input name and a plain message | One place for the valuer-facing message (FR-007, FR-008, FR-009). |
| Warnings | Returned in the result, not raised (negative FCF, negative equity, single-year forecast) | Edge cases in the spec say "shown with a warning", not refused. |

### Data model (Phase 1)

See the spec's Key Entities. In code:

- `CompanyInput` (Pydantic): `company_name: str`, `currency: str` (must equal "INR"), `valuation_date: date`, `free_cash_flow: list[Decimal]` (1 to 10 items, each item has an input label "free cash flow, year N"), `discount_rate: Decimal` (must be between 0 and 1 exclusive), `terminal_growth: Decimal` (must be between −1 and 1 exclusive), `net_debt: Decimal`, `share_count: Decimal` (must be greater than 0), `terminal_value_override: Decimal | None` (for the single-year edge case), `sources: dict[str, str]` (source reference per input).
- `StepRecord` (Pydantic): `step: str`, `formula: str`, `inputs: dict[str, Decimal]`, `source: str`, `result: Decimal`.
- `DcfResult` (Pydantic): `discounted_fcf: list[Decimal]`, `terminal_value: Decimal`, `discounted_terminal_value: Decimal`, `enterprise_value: Decimal`, `equity_value: Decimal`, `value_per_share: Decimal`, `steps: list[StepRecord]`, `warnings: list[str]`.

### Contract (Phase 1)

Public function in `engine/valuation/dcf.py`:

```text
value_dcf(company: CompanyInput) -> DcfResult
    Raises ValuationInputError(input_name: str, message: str) for:
      - missing required input (FR-007): input_name names it, e.g. "free cash flow, year 3"
      - discount_rate <= terminal_growth (FR-008): input_name "terminal growth rate"
      - share_count <= 0 (FR-009): input_name "share count"
      - rate given as whole number, e.g. 12 instead of 0.12 (FR-010): input_name is the rate
      - currency != "INR" (FR-012): input_name "currency"
    Returns DcfResult; no value is returned when an error is raised.
```

Pydantic raises its own validation errors for shape problems; `value_dcf` converts them to `ValuationInputError` so the valuer sees one error type.

### Calculation (as in tests.md)

1. Discounted FCF_t = FCF_t / (1 + r)^t for t = 1..N.
2. Terminal value TV = FCF_N × (1 + g) / (r − g), unless `terminal_value_override` is given.
3. Discounted TV = TV / (1 + r)^N.
4. EV = sum of discounted FCF + discounted TV.
5. Equity = EV − net debt.
6. Value per share = Equity / share count.

Each step appends a `StepRecord` (FR-011).

## Project Structure

### Documentation (this feature)

```text
specs/001-dcf-valuation/
├── spec.md              # Approved requirements (reviewed)
├── tests.md             # Test cases and expected values
├── plan.md              # This file
├── research.md          # Folded into this plan's "Research decisions" table
├── data-model.md        # Folded into this plan's "Data model" section
└── tasks.md             # Created by /speckit-tasks (next step)
```

Research, data model and contract are kept in this one plan file for a feature this small. Split them out if the plan grows past a few pages.

### Source Code (repository root)

```text
engine/
├── __init__.py
└── valuation/
    ├── __init__.py
    ├── models.py        # CompanyInput, StepRecord, DcfResult (Pydantic)
    ├── errors.py        # ValuationInputError
    └── dcf.py           # value_dcf()

tests/
├── __init__.py
├── data/
│   └── synth_a.py       # SYNTH-A inputs (synthetic constants)
└── unit/
    └── test_dcf.py      # T-001 to T-009, one function per ID

pyproject.toml           # Python version, pytest settings, dependencies
requirements.txt         # pydantic, pytest (pinned)
```

**Structure Decision**: single Python package `engine/` with a test folder `tests/` (the "Single project" layout in the Spec Kit template). The web interface (`api/`, `web/`) is added in session 9 and imports `engine/` without changing it. Keeping the engine separate from the API is what makes T-009 (no model calls in the engine) checkable.

## Build order (for tasks.md)

1. Write `tests/unit/test_dcf.py` with T-001 to T-009, and the SYNTH-A constants. Run them: all fail (no code yet).
2. Write `engine/valuation/models.py` and `errors.py`: the types only. T-004, T-006, T-007 start to pass (validation).
3. Write `value_dcf` for the calculation: T-001, T-002 pass.
4. Add the cross-field checks: T-003, T-005 pass.
5. Add the step records: T-008 passes.
6. Add the structural check: T-009 passes.
7. Add the five edge-case tests in `tests.md` and their code (negative FCF warning, negative equity warning, single-year rules, currency).
8. Run all tests; read every changed line; commit on the feature branch with the session tag.

## Risks specific to this feature

| Risk | Mitigation |
|---|---|
| The expected values in `tests.md` were computed by a script, not by hand. | Before step 1, a teammate reproduces T-001 by hand (SC-004). If it differs, fix the test, not the code, and record the change. |
| Pydantic error messages leak into the valuer's view. | `value_dcf` converts every validation error to `ValuationInputError` with a plain message; tested by T-004 and T-007. |
| `Decimal` division by zero when r = g. | The check in step 3 runs before any division; T-003 covers it. |
| AI-made changes weaken a test. | CLAUDE.md rule 4; reviewer checks test diffs first. |

## Deviations as built

1. `free_cash_flow` is `list[Decimal | None]`, not `list[Decimal]`. A `None` marks a missing year, so T-004 can name "free cash flow, year 3". A plain list cannot show which year is missing.
2. `value_dcf` accepts raw input (a mapping) as well as `CompanyInput`, so invalid input raises `ValuationInputError` rather than a Pydantic error. The spec's single error type for the valuer depends on this.
3. Spec gained FR-014 (warnings) and FR-015 (single-year rule), and tests T-010 to T-015, after the edge cases in the spec were turned into tests.

## Complexity Tracking

No constitution violations. Nothing to justify.

## Open questions for the team

1. Should a valuation date after the forecast start be checked against the year labels? Not in spec 001; proposed for feature 002.
2. Is `Decimal` precision of 28 digits acceptable for valuers' reports? Proposed yes; confirm with the professor's reading of the course's Python literacy goal.
