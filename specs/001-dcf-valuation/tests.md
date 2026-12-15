# Tests for feature 001: DCF valuation of one company

Each test is written from the spec before the code. Expected values are calculated with the formulas below and must match by hand within Rs 0.01 (per share) or INR 0.01 crore (other amounts).

## Synthetic input: SYNTH-A

| Input | Value | Source |
|---|---|---|
| Company | SYNTH-A (synthetic) | Made up for the course |
| Currency | INR | Input |
| Free cash flow, years 1–5 (INR crore) | 100, 110, 121, 133.10, 146.41 | Synthetic, grows 10% a year |
| Discount rate | 0.12 | Input |
| Terminal growth rate | 0.05 | Input |
| Net debt (INR crore) | 200 | Synthetic |
| Share count (crore shares) | 10 | Synthetic |

## Formulas

- Discounted FCF in year t = FCF_t / (1 + r)^t, end-of-year.
- Terminal value = FCF_5 × (1 + g) / (r − g), valid only when r > g.
- Discounted terminal value = Terminal value / (1 + r)^5.
- Enterprise value = sum of discounted FCF + discounted terminal value.
- Equity value = Enterprise value − net debt.
- Value per share = Equity value / share count.

## Expected results for SYNTH-A

| Step | Value |
|---|---|
| Discounted FCF, years 1–5 | 89.29, 87.69, 86.13, 84.59, 83.08 |
| Terminal value | 2,196.15 |
| Discounted terminal value | 1,246.15 |
| Enterprise value | 1,676.92 |
| Equity value | 1,476.92 |
| Value per share | 147.69 |

## Test cases

| ID | Type | Covers | Input | Expected result |
|---|---|---|---|---|
| T-001 | Normal | FR-002, FR-003, FR-004, FR-006 | SYNTH-A as above | EV 1,676.92; value per share 147.69 (±0.01) |
| T-002 | Normal | FR-005 | SYNTH-A, net debt 300 | Equity value 1,376.92 (EV 1,676.92 − 300) |
| T-003 | Error | FR-008 | SYNTH-A, terminal growth 0.12 (equal to discount rate) | Stops with error: terminal value undefined; no value returned |
| T-004 | Error (missing data) | FR-007 | SYNTH-A with FCF for year 3 removed | Stops with error naming "free cash flow, year 3"; no value returned |
| T-005 | Error | FR-009 | SYNTH-A, share count 0 | Stops with error; no value per share returned |
| T-006 | Error | FR-001, FR-012 | SYNTH-A, currency USD | Stops with error: only INR supported |
| T-007 | Error (tricky) | FR-010 | SYNTH-A, discount rate 12 (not 0.12) | Stops with error asking for a decimal |
| T-008 | Normal | FR-011 | SYNTH-A | Every step shows formula, inputs and source |
| T-009 | Structural | FR-013 | Search the engine code | No import or call of any language-model library in the valuation module |

## Test cases still to add (from the edge cases in the spec)

- Single-year forecast with terminal value given explicitly: accepted.
- Single-year forecast without terminal value: error.
- Negative FCF in some years: result returned with a loss-making warning.
- Net debt greater than enterprise value: negative equity with a warning.
- Discount rate higher for the same cash flows gives a lower value (User Story 1, scenario 3).

These are added to the test file as the spec is completed, bringing the total past the course target of ten.
