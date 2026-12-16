# 0003. Follow the FAC 112 notes for valuation rules

- **Status:** Accepted
- **Date:** 2026-12-15
- **Deciders:** the team

## Context

Valuation methods have many variants (how to normalise profit, how to treat partly paid shares, what to do with a thinly traded share). We need one agreed source so the code, tests and report stay consistent and can be checked by a marker.

## Decision

Method rules follow the FAC 112 chapter notes on valuation of shares. [valuation-rules.md](../valuation-rules.md) summarises each rule the code applies and lists what is not modelled yet. Tests in `test_methods.py` and `test_fac112_gaps.py` check the formulas against the notes.

Rules this brings in:

- Five methods: market price (VWAP), comparable companies (EV/EBITDA), DCF, ECV and NAV.
- NAV carries nil weight in a going-concern merger.
- An infrequently traded share's market weight passes to CCM.
- The ratio statement gives both companies' face values.

## Consequences

- A rule not in the notes is out of scope unless the team agrees otherwise in a new ADR.
- When a rule changes, update valuation-rules.md, the code and the tests together.
