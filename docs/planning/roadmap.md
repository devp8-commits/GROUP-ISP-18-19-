# Roadmap

## Done

| When | What |
|---|---|
| Session 1 (10 Dec 2026) | Repo, README, three idea cards; reconciliation agent kept as backup |
| Session 2 (15 Dec 2026) | Final idea chosen (swap-ratio valuation agent); starter engine with made-up data, methods, weight scenarios, consistency checks and generated report |
| 16 Dec 2026 | AI weight suggestions with reasons, AI fairness review, per-company weights, SEBI issuer pricing (higher of 90/10-day VWAP), 1000-share ratio format |
| 16 Dec 2026 | Upload web app (`app.py`): Excel workbooks + NSE/BSE price CSVs, automatic run, two valuer gates; draft report in the registered valuer format |
| After session 2 | Methods aligned with FAC 112 notes (five methods including ECV); face value, partly paid NAV and infrequently traded market price; report builder with range of ratios; 43 tests |

Details in [LOG.md](../../LOG.md).

## Next

| # | Milestone | Done when | Docs |
|---|---|---|---|
| 1 | Agree the agent layer design | Team reviews [design/agent-layer.md](../design/agent-layer.md); open questions turned into ADRs | Design, Decisions |
| 2 | Wrap engine functions as tools | Tool wrappers exist and return the same values as the engine; tests added | Architecture |
| 3 | Agent loop with the two valuer gates | Agent runs end to end on the sample data and pauses at both gates | Design |
| 4 | Traceability check | Draft with an untraced number is rejected | Design |
| 5 | ~~Real-style inputs~~ **Done** | Excel financials and share price CSV read in place of JSON | Architecture |
| 6 | More consistency checks and tests | Planted problems in test data are all caught | Engineering |
| 7 | Rules not yet modelled | Items in [valuation-rules.md](../valuation-rules.md) "Not modelled yet" added or marked out of scope | Engineering |
| 8 | Demo and write-up | Demo run on made-up data; report compared with public swap-ratio reports | Product |

Owners and dates: to be agreed by the team.

## Risks

- **LLM writes numbers that are wrong.** Mitigated by tools-only arithmetic and the traceability check.
- **Valuation rules misread from the notes.** Mitigated by tests written from worked examples in the notes.
- **Setup problems on laptops** (seen in session 1). Mitigated by standard-library-only Python.
