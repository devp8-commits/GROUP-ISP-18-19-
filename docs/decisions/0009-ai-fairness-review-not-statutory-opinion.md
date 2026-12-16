# 0009. AI fairness review, not a statutory fairness opinion

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** the team

## Context

FinValue should say whether the valuation is fair, with reasons. In India, the fairness opinion on a share exchange ratio for a listed company must come from a SEBI-registered merchant banker (SEBI master circular on schemes of arrangement), and the valuation from an IBBI-registered valuer.

## Decision

- `src/fairness_review.py` produces an **AI fairness review**: checks with severities, a verdict (Fair / Fair with reservations / Not fair), a confidence level and questions for the valuer.
- It is laid out like a merchant banker's fairness opinion (scope, basis, findings, conclusion, caveats) and appears as Annexure 6 of the report and as a card in the app.
- Every place it appears says it supports the Registered Valuer, the Audit Committee and the merchant banker and is **not** the statutory fairness opinion.

## Consequences

- The review is useful to its intended readers without claiming a legal role it cannot have.
- Checks are deterministic and listed in the design doc; an LLM may later add narrative but not change verdicts.
