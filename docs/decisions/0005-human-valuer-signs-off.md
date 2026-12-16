# 0005. The registered valuer decides weights and signs off the ratio

- **Status:** Accepted
- **Date:** 2026-12-15
- **Deciders:** the team

## Context

In an Indian merger the share exchange ratio is recommended by a registered valuer and approved by the boards. Method weights and key assumptions are professional judgement. An agent cannot take that responsibility.

## Decision

The agent prepares and drafts; the registered valuer decides. Specifically, the valuer:

- sets the method weights and key assumptions (WACC, growth, forecasts, normalisation adjustments),
- accepts or fixes each consistency issue,
- chooses the final ratio and signs off.

Every report is marked as a draft for review by a registered valuer, and section 6 lists the decisions left to the valuer.

## Consequences

- The agent design has two approval gates: weights and assumptions, then final sign-off ([design/agent-layer.md](../design/agent-layer.md)).
- The agent may describe what the FAC 112 notes say about weights, but does not pick them.
- Valuer decisions are recorded in the report so the outcome can be audited.
