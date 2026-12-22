# How FinValue calculates values, weights and the ratio

These are the rules the website (`index.html`) follows after the figures have been read from the annual reports (see `EXTRACTION_RULES.md`). The Python report engine has its own notes in `docs/valuation-rules.md` on the `main` branch.

**Checked 22 Dec 2026:** every formula below was compared with the website's code, and one whole case was recalculated by a separate program. See [docs/WORKED_EXAMPLE.md](docs/WORKED_EXAMPLE.md) for the case step by step, and run `node tests/run-worked-example-test.js` to repeat the check.

All amounts are in ₹ crore and shares in crore, unless stated otherwise. A method with no value stays NA: FinValue never fills in a missing value.

## 1 · Value per share by method (`arValues`)

| Method | Rule | Not used when |
|---|---|---|
| **Net asset value (NAV)** | Total equity ÷ shares | Total equity is missing or not positive |
| **Earnings capitalisation (ECV)** | Maintainable profit ÷ capitalisation rate ÷ shares | Profit is not positive, or no capitalisation rate is entered |
| **Comparable companies (CCM)** | (EBITDA × peer EV/EBITDA − borrowings + cash) ÷ shares | EBITDA can't be built, no multiple is available, or the equity value is ≤ 0 |
| **Market price (MP)** | The higher of the 90-trading-day VWAP and the 10-trading-day VWAP | No NSE/BSE price history is available |
| **Discounted cash flow (DCF)** | (Enterprise value − borrowings + cash) ÷ shares, as below | NOPAT ≤ 0, invested capital ≤ 0, WACC not at least 1 point above long-term growth, or EV < net borrowings |

Definitions used across the methods:

- **Maintainable profit (ECV):** each year's profit, with exceptional items removed. In a year that had exceptional items, profit = (PBT − exceptional items) × (1 − tax rate). Maintainable profit is the average of this year and last year, or this year alone if last year is missing.
- **EBITDA:** (PBT − exceptional items) + finance costs + depreciation − other income.
- **Shares outstanding:** share capital ÷ face value, tested against profit ÷ EPS and the count in the NSE filing (`checkShares`). Within 15% is fine. Up to 2× apart gives a warning. More than 2× apart is treated as a misread: it is corrected only if the NSE filing confirms it, otherwise the valuer is asked before the case is created.
- **Previous year:** left out when the previous column covers less than a full year (`arPeriod`), so a part-year profit is never averaged with a full year.
- **Market capitalisation:** market price (VWAP) × shares. Shown for size only.
- **VWAP:** total turnover ÷ total volume over the window, taken from the NSE or BSE CSV, ending the day before the valuation date (or before the merger announcement).

### DCF without management projections

Free cash flow is built from this year's annual report:

1. **EBIT** = (PBT − exceptional items) + finance costs. **NOPAT** = EBIT × (1 − tax rate).
2. **Return on invested capital:** ROIC = NOPAT ÷ (equity + borrowings − cash). New investment earns RONIC = the higher of ROIC and WACC.
3. **Reinvestment rate** = growth ÷ RONIC, kept between 0% and 90%. Free cash flow = NOPAT × (1 − reinvestment rate).
4. **WACC:**
   - Cost of equity = the capitalisation rate (12% if none is entered).
   - Cost of debt = finance costs ÷ borrowings, kept between 6% and 14% (9% if there are no borrowings). It is used after tax.
   - Equity is weighted at market value (VWAP × shares) when a VWAP is known, otherwise at book value.
5. **Forecast:** grow NOPAT for 5 years at the growth rate (default 6%). Terminal value = year-5 NOPAT × (1 + long-term growth) × (1 − its reinvestment rate) ÷ (WACC − long-term growth). Long-term growth defaults to 4%.
6. **Defaults:** tax rate 25.17% (the new-regime corporate rate) unless the valuer enters another.

### Peer EV/EBITDA multiple (`parsePeersCSV`)

1. Peer EV = market cap + borrowings + minority interest − cash.
2. Drop a peer if its EBITDA ≤ 0, its EV ≤ 0, or it has no market cap.
3. With 5 or more peers, drop multiples outside 1.5 × the interquartile range.
4. Use the **median** of the peers that are left. 4 to 8 peers are recommended.
5. Automatic peers are up to 8 companies in the same sector, closest in EBITDA. Two-wheelers, automobiles, and solar and wind equipment are topped up from a related sector when fewer than 3 peers are usable, and the result says so.

### Thin trading (SEBI ICDR "frequently traded" test)

A share counts as thinly traded if shares traded in the 240 trading days before the valuation date are less than 10% of shares outstanding. It is also thinly traded if the valuer ticks "Listed but infrequently traded".

## 2 · Suggested weights

### Cases built from annual reports (`factSuggest`)

A method is weighted only if it has a value for **both** companies, and both companies get the same weights, so the ratio compares like with like.

Until Dec 2026 this was a fixed table (market price 50%, the rest split equally), so every listed case came out at 50/16/18/16/0. Now each method's weight is scaled by how reliable it is for these two companies.

**1. Starting weights** (going concern, common Indian swap-ratio practice; market price is usually the largest single weight for listed companies): MP 40, CCM 20, DCF 20, ECV 20, NAV 0.

**2. Reliability factor for each company** (1 = normal):

| Method | Factor |
|---|---|
| Market price | Shares traded in 240 days ≥ 50% of shares: 1.25 · 10–50%: 1.0 · below 10% (thinly traded, SEBI ICDR): 0.5 · can't be tested (under 240 days of prices): 0.9. VWAP window under 90 trading days: × 0.8 |
| Earnings capitalisation | Profit change in a year ≤ 15%: 1.15 · 15–35%: 0.9 · over 35%: 0.65 · only one year: 0.8. Profit after tax above profit before tax (one-off items): × 0.75 |
| DCF | No management projections: 0.8. Profit growing over 15%: × 1.25 (only the DCF prices growth) · falling over 15%: × 0.85. Return on capital below WACC: × 0.85 |
| Comparable companies | Peers 5+: 1.1 · 4: 1.0 · 3: 0.8 · fewer: 0.5. Highest ÷ lowest peer multiple over 3×: × 0.8. Bank / NBFC: × 0.3 |
| NAV (a starting share, not a factor) | Bank / NBFC or holding company: 20 · return on equity below the capitalisation rate: 10 · otherwise 0 (going concern) · no earnings method at all: 40 |

**3. Combine:** a method is weighted only if it has a value for **both** companies. Its weight = starting weight × the average of the two companies' factors (NAV: the larger of the two starting shares). Both companies get the same weights, so the ratio compares like with like.

**4. Round** (`roundWeights`): scale to 100% in steps of 5%. Each method first gets its whole steps, with at least 5% for any method the model weights. The steps left over go one by one to the methods that lost the most in rounding down. If two are equal, the step goes to the method whose weaker factor is higher, because it is more reliable for both companies.

- **Changed 22 Dec 2026:** the whole leftover used to go to the largest weight, which could push it several points above its exact value. In the worked example market price was 43.7% before rounding but 50% after; it is now 45%.
- Each reason on screen and in the PDF says which facts moved the weight.
- **Confidence:** High with 3 or more weighted methods and an average factor of at least 0.8; Medium with 2 methods or lower factors; Low with 1.
- Tests: `node tests/run-weight-tests.js`.
- A method with a value for only one company gets 0%, with a note saying what to add for the other company.

### AI suggestion (`checkAiWeights`)

For cases built from annual reports, the AI may suggest weights after the rules have run. It is given the facts and the rule-based weights, but not the ratio. Its suggestion is used only if all of these hold, otherwise the rule-based weights stay:

1. Only methods with a value for both companies are weighted, and both companies get the same weights.
2. Every weight is a multiple of 5, and they total 100%.
3. No weight is more than 20 points from the rule-based weight.
4. A reason is given for every method.

It belongs to the exact values it was made for and is dropped if they change. Different AI models can suggest different weights for the same case, so the rule-based weights are always shown beside it and can be used instead.

### Published cases in the library (`suggestFor`, nearest precedent)

1. Each company is described by seven facts, each with a weight in the comparison: listed (2), thinly traded (2), has projections (2), has listed peers (1.5), holding company (3), loss-making (2), financial sector (1).
2. Find the 5 most similar companies in the other library cases. The case being viewed is always left out.
3. Average their valuers' weights, closer cases counting more (weight ÷ (1 + distance)). Only methods this company has a value for are included.
4. Round to multiples of 5% and give any remainder to the largest weight.
5. If no precedent helps, share 100% equally over the available methods other than NAV.
6. **Confidence:** High if the average distance is under 1, Medium under 3, otherwise Low.

The Registered Valuer approves or changes the weights at **Gate 1**. The suggestion is never final on its own.

## 3 · Consistency checks (`checks`)

Checks 1–4 must pass before the valuer can approve the weights at Gate 1. Checks 5 to 7 are advisory: they don't block Gate 1, but the reason must be explained in the report.

1. Same valuation date for both companies.
2. Same currency.
3. Every weighted method has a value.
4. Weights add up to 100% for each company.
5. *(advisory)* Methods available for both companies are weighted alike.
6. *(advisory)* Weighted method values for each company are within 3× of each other (highest ÷ lowest). When they aren't, the check says "Explain" and names the two methods, their values and weights.
7. *(advisory, annual-report cases)* Shares outstanding match profit ÷ EPS within 15%.

## 4 · Ratio (`ratioOf`, `ratioPair`)

- **Relative value per share** = Σ (method value × weight).
- **Exchange ratio** = relative value of the transferor ÷ relative value of the transferee, which is the number of transferee shares per transferor share.
- **The ratio is stated in one of two forms,** with face values given as the standard wording requires:
  - **Fixed transferee shares:** "1000 shares of the transferee for every N of the transferor", where N = 1000 ÷ ratio, rounded.
  - **Fixed transferor shares:** "N shares of the transferee for every 100 (or 10) of the transferor", where N = ratio × 100 (or 10), rounded.
- **Finer base when rounding matters** (`ratioBasis`, annual-report cases): if stating the ratio in whole shares would move it by more than 0.25%, ten times as many shares are used, for example 10,000 : 635 instead of 1,000 : 64. Every ratio in the case then uses the same base.
- Fractional entitlements are consolidated and sold by a trustee.
- **Ownership after the merger** (`ownership`): new shares = transferor's shares × the stated ratio. Each side's share = its shares ÷ (transferee's shares + new shares). It assumes neither company holds the other's shares.
- **Check against the market** (`marketCheck`): market-only ratio = transferor's VWAP ÷ transferee's VWAP, which splits the merged company exactly as market cap does. The difference = exchange ratio ÷ market-only ratio − 1. It is information only and never changes the ratio.
- **What moves the ratio** (`ratioDrivers`): the ratio worked out again with one weighted value 10% higher, everything else unchanged.

## 5 · Scenarios and the fairness review

1. **Scenarios** (`scenarios`):
   - Equal weights across the market and income methods (MP, CCM, DCF, ECV) available for both companies.
   - Each of those methods on its own.
   - The sample case uses its own named scenarios instead.
2. **AI fairness review** passes only when all three of these hold:
   - The arithmetic traces back to the inputs.
   - The assumptions are consistent.
   - The approved ratio sits inside the scenario range.

   The review supports the valuer, Audit Committee and merchant banker. It is **not** the statutory fairness opinion.
3. **AI text never supplies numbers.** The Board summary and the explanation of the ratio are refused if they contain a number that isn't in the case (`strayNumbers`).
4. The Registered Valuer signs off the final ratio at **Gate 2**, after the Rule 8(3) details are complete.

## Not modelled yet

- **Consolidated figures.** Company figures are standalone, while market prices and peer multiples cover whole groups. In the worked example, a rough estimate on consolidated figures moves the ratio from about 1,000 : 63.5 to between 1,000 : 61 and 1,000 : 62.
- **Bank deposits and investments.** Only cash and cash equivalents are added back in the comparable companies and DCF methods, although other income is left out of EBITDA.
- Management projections for the DCF. The DCF is built from one year's figures.
- Weighted-average profit (weights 1, 2, 3) and more than two years of profit for ECV.
- Adjustments to book equity for NAV: revaluation of assets, removing goodwill or fictitious assets, contingent liabilities.
- Control premiums and discounts for lack of marketability.
- Different weights for the two companies when they are in different situations (for example one listed, one unlisted), beyond what the valuer sets at Gate 1. The suggestion uses both companies' facts but keeps one common set of weights.
