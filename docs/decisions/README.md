# Decisions (ADRs)

An architecture decision record (ADR) is a short note on one decision: the situation, what we chose, and what follows from it. They let a new member, or a marker, see why the project looks the way it does.

## How to add one

1. Copy [0000-template.md](0000-template.md) to the next number, e.g. `0006-short-title.md`.
2. Fill it in. Keep it to one page.
3. Start as **Proposed**; change to **Accepted** once the team agrees (in a PR review or a session, noted in LOG.md).
4. Never delete an ADR. If a decision changes, write a new one and mark the old one **Superseded by ADR NNNN**.

## Index

| # | Decision | Status |
|---|---|---|
| [0001](0001-swap-ratio-valuation-agent.md) | Build the swap-ratio valuation agent | Accepted |
| [0002](0002-python-standard-library-only.md) | Python standard library only for the engine | Accepted, amended by 0006 |
| [0003](0003-fac112-notes-as-method-rulebook.md) | Follow the FAC 112 notes for valuation rules | Accepted |
| [0004](0004-deterministic-engine-llm-orchestrates.md) | Deterministic engine; the LLM orchestrates and never calculates | Proposed |
| [0005](0005-human-valuer-signs-off.md) | The registered valuer decides weights and signs off the ratio | Accepted |
| [0006](0006-excel-uploads-with-openpyxl.md) | Excel uploads with openpyxl | Accepted |
| [0007](0007-report-in-registered-valuer-format.md) | Draft report in the registered valuer format | Accepted, amended by 0010 |
| [0008](0008-rule-based-weight-advisor.md) | Suggest weights from each company's facts, with reasons | Accepted |
| [0009](0009-ai-fairness-review-not-statutory-opinion.md) | AI fairness review, not a statutory fairness opinion | Accepted |
| [0010](0010-real-practice-pricing-and-ratio-format.md) | Real-practice issuer pricing and ratio format | Accepted |
