# Tasks: Feature 1, two-method swap ratio with a weighting check

Done in order. Each task has a test. The AI builds one task at a time, and a task is done only when its test passes.

1. **Load and validate the input** (covers MUST 1, 8)
   - Test: a file with a missing field, weights that add to 90%, 20 price days, or out-of-order dates each stops the run with a plain-English message and produces no ratio.
   - Test: the sample file loads without error.

2. **Compute VWAP and NAV per share** (covers MUST 2, 3)
   - Test: a hand-calculated 3-day window (with a 3-day window set in the test input) gives the expected VWAP to 2 decimal places.
   - Test: NAV per share equals net assets divided by shares outstanding for a known pair.

3. **Compute weighted value and the swap ratio** (covers MUST 4, 5)
   - Test: with 50% / 50% weights, a hand-calculated example gives the expected ratio to 4 decimal places.
   - Test: weights of 60% / 50% are rejected (MUST 8 again, checked here).

4. **Build the sensitivity table** (covers MUST 6)
   - Test: the table has exactly 11 rows, from 0% to 100% market-price weight in 10% steps.
   - Test: the row at 100% market price equals the ratio from market price alone; the row at 0% equals the NAV-only ratio.

5. **Add source traces and warnings** (covers MUST 7, 9)
   - Test: every figure line in the output names its input file, company and field or date.
   - Test: two companies with 60-day and 30-day windows produce the warning in plain English, and the output is still written.
   - Test: the input file's checksum (or byte content) is unchanged after a run (MUST NOT 3).

After task 5: run `/speckit-converge` to compare the code with `spec.md`, `plan.md` and this list.
