# Product overview

## One line

An agent that values both companies in an Indian share-swap merger with several methods, shows how method weights move the result, and drafts the share exchange ratio report for a registered valuer to review and sign.

## Who it is for

Analysts at registered valuers, merchant bankers or company finance teams working on an Indian merger or amalgamation. The final user who signs is the **registered valuer**; the boards then approve the ratio.

## The problem

- A share-swap merger needs a fair share exchange ratio. Valuers value both companies with several methods, weight them and recommend a ratio.
- Building the models and the report takes weeks.
- Input errors or inconsistent assumptions between the two valuations can upset shareholders and draw objections at NCLT.

## What the agent does

1. Reads both companies' financials and share price history.
2. Values each company with five methods: market price (VWAP), comparable companies (EV/EBITDA), DCF, earnings capitalisation value (ECV) and net asset value (NAV).
3. Shows how different method weightings change the swap ratio.
4. Checks that both valuations use consistent assumptions and flags mismatches.
5. Drafts the share exchange ratio report, with every number traced to its source.

## What a human still decides

- Method weights and key assumptions (WACC, growth, forecasts, normalisation adjustments).
- The final ratio, the sign-off, and board approval.

The agent prepares; it never signs. See [ADR 0005](../decisions/0005-human-valuer-signs-off.md).

## Scope for this project

| In scope | Out of scope |
|---|---|
| Two companies, one merger | Multi-party schemes, demergers |
| Made-up input data | Real client data |
| Five methods from the FAC 112 notes | Methods the notes do not cover |
| Draft report in Markdown | Final valuation opinion, fairness opinion, NCLT filings |
| Weight sensitivity scenarios | Choosing the weights for the valuer |

Rules not yet modelled are listed at the end of [valuation-rules.md](../valuation-rules.md).

## How we will know it works

- The computed ratio matches a hand calculation on the sample data.
- Every number in the report can be traced to an input file or a workings line.
- Consistency checks catch the mismatches we plant in test data.
- The report follows the format of public swap-ratio reports from past Indian mergers.

## Competition

Swap ratios today are prepared by registered valuers and Big 4 firms, often with a separate fairness opinion. We have not found an agent that builds the multi-method valuation and drafts the report for smaller valuers (still to verify). Full idea card: Idea 4 in [ideas.md](../../ideas.md).
