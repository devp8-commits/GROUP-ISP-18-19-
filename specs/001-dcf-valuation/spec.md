# Feature Specification: DCF Valuation of One Company

**Feature Branch**: `feature/001-dcf-valuation`

**Created**: 2026-12-15

**Status**: Draft (awaiting team review and professor approval)

**Input**: Build the first piece of the valuation engine: a discounted cash flow (DCF) value per share for one company, from validated inputs. Each number is traceable to its input.

**Data**: synthetic company "SYNTH-A" only. No real company data.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Value one company by DCF (Priority: P1)

A registered valuer (the user) gives the system one company's forecast free cash flows, discount rate, terminal growth, net debt and share count. The system returns the DCF enterprise value, equity value and value per share, and shows each step so the valuer can check it.

**Why this priority**: DCF is the income-based method in the research deck (slide 4), and the Philips case shows two DCF values can differ by six to eight times, so a traceable DCF is the base for every later method and check.

**Independent Test**: Give the engine the synthetic company SYNTH-A and check the result against a hand-calculated value per share.

**Acceptance Scenarios**:

1. **Given** five years of forecast free cash flow, a discount rate of 12%, terminal growth of 5%, net debt and a share count, **When** the valuer runs the DCF, **Then** the system returns enterprise value, equity value and value per share, each equal to the hand-calculated value within Rs 0.01.
2. **Given** the same inputs, **When** the valuer asks for the steps, **Then** each step shows its formula, its inputs and their source.
3. **Given** a valid DCF result, **When** the valuer changes only the discount rate, **Then** the value per share changes in the expected direction (a higher rate gives a lower value).

---

### User Story 2 - Refuse incomplete or inconsistent inputs (Priority: P2)

If an input is missing or inconsistent, the system stops and tells the valuer what is wrong. It does not fill the gap.

**Why this priority**: The research deck names management-supplied data and valuer independence as areas that get scrutinised. A silent gap would undermine the report.

**Independent Test**: Give the engine broken inputs and check that each one is rejected with the right message.

**Acceptance Scenarios**:

1. **Given** the forecast free cash flow is missing for one year, **When** the valuer runs the DCF, **Then** the system stops with an error naming the missing year and the input, and returns no value.
2. **Given** a terminal growth rate equal to or higher than the discount rate, **When** the valuer runs the DCF, **Then** the system stops with an error explaining that the terminal value is undefined.
3. **Given** a share count of zero or less, **When** the valuer runs the DCF, **Then** the system stops with an error and returns no value per share.

---

### Edge Cases

- A forecast with a single year: the system accepts it only if the terminal value is stated as an explicit input. Otherwise it stops with an error.
- Negative free cash flow in some years: accepted; the result is shown with a warning that the company is loss-making in those years.
- Net debt larger than enterprise value: equity value is negative; the system shows it and warns that the value per share is not meaningful for a share swap.
- Discount rate or terminal growth given as a percentage (12) rather than a decimal (0.12): the system stops with an error asking for a decimal.
- Currency missing or not Indian rupees: the system stops with an error. Only INR is supported in this feature.

## Requirements *(mandatory)*

### Functional Requirements

Each requirement is proven by the test listed in the **Proven by** column (see `tests.md`, to be written with the plan).

| ID | Requirement | Proven by |
|---|---|---|
| FR-001 | The system MUST accept a forecast of free cash flow for one to ten years, in INR crore, with one value per year. | T-001, T-006, T-015 |
| FR-002 | The system MUST discount each year's free cash flow at the stated discount rate, using end-of-year discounting. | T-001, T-014 |
| FR-003 | The system MUST compute a terminal value with the Gordon growth formula from the final year's free cash flow and the terminal growth rate. | T-001, T-003 |
| FR-004 | The system MUST return enterprise value as the sum of discounted free cash flows and the discounted terminal value. | T-001 |
| FR-005 | The system MUST return equity value as enterprise value minus net debt. | T-002 |
| FR-006 | The system MUST return value per share as equity value divided by the share count. | T-001 |
| FR-007 | The system MUST stop with an error, and return no value, when any required input is missing, naming the input. | T-004 |
| FR-008 | The system MUST stop with an error when the terminal growth rate is equal to or higher than the discount rate. | T-003 |
| FR-009 | The system MUST stop with an error when the share count is zero or less. | T-005 |
| FR-010 | The system MUST stop with an error when a rate is given as a whole number instead of a decimal (for example 12 instead of 0.12). | T-007 |
| FR-011 | The system MUST show the formula, input values and source for each step of the calculation. | T-008 |
| FR-012 | The system MUST accept only INR and stop with an error for any other currency. | T-006 |
| FR-013 | The system MUST NOT use any language model to compute a number. All numbers come from this calculation. | T-009 |
| FR-014 | The system MUST return a warning, and still return the result, when any year's free cash flow is negative or when equity value is negative. | T-010, T-011 |
| FR-015 | The system MUST accept a single-year forecast only when the terminal value is given as an explicit input; otherwise it MUST stop with an error naming the terminal value. | T-012, T-013 |

### Key Entities *(include if feature involves data)*

- **Company input**: company name, currency, valuation date, forecast free cash flow per year (INR crore), discount rate, terminal growth rate, net debt (INR crore), share count (crore shares), source reference for each input.
- **DCF result**: discounted cash flows per year, discounted terminal value, enterprise value, equity value, value per share, list of warnings, calculation steps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All nine test cases for the normal and error paths pass (T-001 to T-009).
- **SC-002**: The DCF value per share for SYNTH-A matches the hand calculation to within Rs 0.01.
- **SC-003**: Each error case in the Acceptance Scenarios returns a message naming the problem, in under one second.
- **SC-004**: A teammate who did not write the code can read the calculation steps and reproduce the value per share by hand.

## Assumptions

- Free cash flow is the amount available to all providers of capital after operating costs and investment; it is an input and is not computed in this feature.
- The valuation uses end-of-year discounting and one terminal value at the end of the forecast.
- Net debt and share count are given as inputs at the valuation date; the system does not reconcile them with balance sheets.
- Values are in INR crore; share count is in crore shares.
- The synthetic company SYNTH-A is the only dataset in this feature.
- Comparable multiples, net asset value, market price, the swap ratio and the sensitivity table are later features (002 onward).

## Out of Scope for This Feature

- Computing free cash flow from financial statements.
- Mid-year discounting or other conventions.
- Any method other than DCF.
- Any user interface (the feature is a Python function with tests; the interface comes in session 9).
- Any use of an AI model.
