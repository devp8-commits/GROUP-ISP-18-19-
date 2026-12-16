# 0001. Build the swap-ratio valuation agent

- **Status:** Accepted
- **Date:** 2026-12-15
- **Deciders:** Dev Patel, Krish Patel, Dakshil Shah, Daksh Patel

## Context

In session 1 we shortlisted finance agent ideas (full cards in [ideas.md](../../ideas.md)). We needed one idea with a real, costly pain, data we can make up, and a clear place where a human keeps the final call.

## Decision

Build Idea 4: an agent that values both merging companies with several methods, tests method weightings and drafts the share exchange ratio report for a registered valuer.

## Options considered

- **Chargeback evidence agent:** clear pain and short deadlines, but less finance modelling.
- **M&A due-diligence red-flag agent:** our earlier favourite; costly pain and messy documents, but a mock data room is a lot of made-up material to build.
- **Settlement reconciliation agent:** backup only; the market is crowded (Razorpay Recon, Recko, OneCap, Cashfree).
- **Swap-ratio valuation agent:** strong alternative in the same M&A space; the work is structured, the methods are in our course notes, and the valuer clearly keeps the final call.

## Consequences

- Valuation rules come from the FAC 112 notes ([ADR 0003](0003-fac112-notes-as-method-rulebook.md)).
- We need made-up financials for two companies and public swap-ratio reports as format examples.
- The human role is built into the design ([ADR 0005](0005-human-valuer-signs-off.md)).
