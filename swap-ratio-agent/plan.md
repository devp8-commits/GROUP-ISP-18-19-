# Plan: Feature 1, two-method swap ratio with a weighting check

Follows `spec.md` and `constitution.md`. Covers how, not what.

## Components

1. **Input loader and validator**: reads the input file, checks every required field, and stops with a plain-English message on any failure in MUST 8.
2. **Valuation calculator**: computes VWAP, NAV per share, weighted value per share, the swap ratio and the 11-row sensitivity table.
3. **Trace writer**: attaches the source (file, company, field or date) to every figure and writes the output file.
4. **Warning checker**: compares the two price windows and adds a warning when they differ.

## Files

- `swap_ratio.py`: all four components above, in one module.
- `test_swap_ratio.py`: unit tests, one group per MUST in `spec.md`.
- `data/sample_companies.csv`: made-up data for Acquirer Ltd and Target Ltd (at least 60 trading days each, with volume).
- `output/` (created on run): the output file. Never overwrites an input.

No other documents, no research, no extra folders.

## Approach

1. Load the CSV and check the fields and the weights (MUST 1, 8).
2. For each company: sort the window by date, compute VWAP over the last N trading days, compute NAV per share (MUST 2, 3).
3. Combine the two values with the human's weights (MUST 4).
4. Divide target value by acquirer value, round to 4 decimals (MUST 5).
5. Loop over 11 weight pairs to build the sensitivity table (MUST 6).
6. Write each figure with its source and the warnings in plain English to a new output file (MUST 7, 9).

## Tests

The Python standard library `unittest` module. Hand-calculated expected values use small made-up numbers (for example, a 3-day window) so a person can check them with a pencil.

## Risks and how the plan handles them

- **Wrong weights silently change the ratio.** The sensitivity table shows the effect of every weight split. The agent never picks one.
- **Thin or stale price data.** The 30-day minimum (MUST 8) stops the run.
- **Regulatory detail.** Version 1 does not claim to meet any regulation. The output is labelled a draft for a registered valuer.
