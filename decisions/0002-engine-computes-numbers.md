# 0002: A deterministic engine computes every number; the agent does not

Status: Accepted (team draft, session 3)

## Context

Language models can produce plausible but wrong numbers. A swap-ratio report that a valuer signs must not contain a figure that no calculation produced. The Philips India NCLT case (research deck, slide 7) shows that valuations are challenged on their numbers and assumptions.

## Decision

- All valuation figures are computed by Python functions in the engine, which are unit-tested against hand calculations.
- The agent (a Claude model called through tools) may read engine output, explain it, compare results and draft text. It may not produce any figure that is not in engine output.
- A guard checks every number in a draft against engine output and blocks the draft when a number is unknown (introduced in session 7).
- The engine makes no language-model calls (requirement FR-013 in spec 001).

## Consequences

- Each number can be traced to a formula and an input.
- The agent cannot be used to make up a valuation.
- Engine tests must be written before the agent can rely on the engine.
