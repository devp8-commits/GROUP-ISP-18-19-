# Spec: Feature 1, two-method swap ratio with a weighting check

## Feature in one line

An agent that reads made-up figures for two companies, values each on two methods (market price and net asset value), combines them with weights a human has set, and shows the resulting swap ratio with a sensitivity table. Every number is traced to its source.

## Who it is for

An analyst at a registered valuer, merchant banker or company finance team, preparing the first draft of a share-swap ratio for an Indian merger.

## MUST

1. Read two companies' data from one input file: company name, role (acquirer or target), shares outstanding, net assets, daily closing prices and daily traded volume with dates, and the weights for each method.
2. Compute market value per share as the volume-weighted average price (VWAP) over the window of trading days stated in the input (default 60 trading days).
3. Compute net asset value (NAV) per share as net assets divided by shares outstanding.
4. Compute each company's weighted value per share from the two methods, using the weights in the input. The two weights must add up to 100%.
5. Compute the swap ratio as target value per share divided by acquirer value per share. State it as: "X new acquirer shares for each 1 target share", rounded to 4 decimal places.
6. Produce a sensitivity table: the swap ratio for market-price weights from 0% to 100% in steps of 10% (11 rows).
7. Show the source of every figure: input file, company and field or date.
8. Stop with a plain-English error, and produce no ratio, when: weights do not add to 100%; any required field is missing; NAV per share is zero or negative; fewer than 30 trading days of prices exist; dates are duplicated or out of order.
9. Show a warning, and still produce the output, when the two companies use different price windows.

## MUST NOT

- Use, fetch or store real company, investor or live market data.
- Choose or suggest method weights or the final ratio.
- Change or delete the input file. Output goes to a new file.
- Show a ratio without its source trace.

## OUT OF SCOPE (version 1)

- Discounted cash flow, comparable company multiples, and any other method.
- Fairness opinion wording, the NCLT report format, and Word or PDF output.
- Tax, stamp duty, and treatment of preference shares or options.
- Any user interface beyond the command line.
- Signatures, approvals or sign-off of any kind.

## Clarifications

These are the answers I have assumed for version 1. Each one needs your confirmation before `/speckit-plan` is run.

- **Q: Which companies does the test data describe?**
  A: Two made-up companies: Acquirer Ltd (acquirer) and Target Ltd (target).
- **Q: Over how many trading days is the market price averaged?**
  A: 60 trading days by default. The input can set another window, from 30 days up to 250.
- **Q: How is the market price averaged?**
  A: VWAP: the sum of (close × volume) divided by the sum of volume, over the window.
- **Q: Who sets the method weights?**
  A: The human writes them into the input file. There is no default weight. The agent never picks them.
- **Q: What happens if the two companies use different windows?**
  A: The agent still runs and prints a warning in plain English.
- **Q: How is the ratio rounded?**
  A: 4 decimal places, stated as shares per 1 target share.
- **Q: Which currency?**
  A: INR, shown in rupees with two decimal places.

## Acceptance

Feature 1 is done when every MUST above has a passing test, the sample run uses only made-up data, and every output line shows its source.
