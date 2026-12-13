# Constitution: Swap-ratio valuation agent

Written once, changed rarely and on purpose. Every feature in this folder follows these rules.

## Five principles

1. **The LLM reasons, code enforces, humans decide.** The language model may read documents, explain a method and draft wording. Code does every calculation and every rule check. A registered valuer decides the method weights, the assumptions and the final ratio.
2. **Start simple.** Build one valuation method, then the next. No feature is added until the one before it passes its tests.
3. **Test every task.** Every requirement in a spec has at least one test that proves it. A task is not done until its test passes.
4. **Never delete files.** The agent never deletes or overwrites an input file. Outputs go to a new file.
5. **Plain English.** Every message, warning and report line is written in plain English that a board member can read.

## STACK

- Python 3, standard library only (csv, json, datetime, unittest). No third-party packages in version 1.
- No network access. The agent never fetches live share prices or company filings.

## CONVENTIONS

- Every figure in an output carries its source: the input file, the company and the field or date it came from.
- Money is in Indian rupees (INR). Share counts are whole numbers. Ratios are rounded to 4 decimal places.
- Each feature has its own folder section in `spec.md`, `plan.md` and `tasks.md`.

## LIMITS

- Only made-up data in this repository. Never real company, investor or market data.
- Never output a swap ratio without its full source trace.
- Never choose the method weights or the final ratio for the user. The weights come from a human-written input.
- Never present agent output as a valuation opinion. Output is a draft for a registered valuer to review and sign. Regulatory requirements for swap ratios in India (Companies Act, NCLT, SEBI for listed companies) must be checked with a registered valuer before any real use.
