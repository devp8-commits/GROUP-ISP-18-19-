# 0008. Suggest weights from each company's facts, with reasons

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** the team

## Context

The product idea is that FinValue suggests the valuation weights with strong reasoning. Real filings show weights vary widely by case (for example 100% market price for a listed issuer and 100% net asset value for an unlisted, asset-heavy company), so one fixed default set does not fit. The LLM layer is not built yet, and numbers must stay traceable (ADR 0004).

## Decision

- Weights are suggested per company by transparent rules (`src/weight_advisor.py`): each method is scored 0–3 from facts (listing, trading frequency, peers, forecast length, earnings history and volatility, asset intensity), scaled to 100% in 5% steps.
- Each weight comes with its reason, the facts behind it, what would change it, and a confidence level.
- A listed issuer allotting shares to an unlisted company's shareholders gets 100% market price, because SEBI ICDR regulation 164 sets the minimum issue price.
- The two companies can now have different weights throughout the engine, report and app.
- The suggestion pre-fills the valuer's approval form; the valuer decides (ADR 0005).
- The rules do not cite any course notes, so they stand whatever the team decides about FAC 112 references (PR #19).

## Consequences

- The same rules give the same suggestion every time, and every reason can be checked against the inputs.
- A future LLM can rewrite the reasons in fuller prose but must not change the scores or weights.
- Thresholds (3 peers, 3-year forecast, 60% asset intensity, 50% volatility) are judgement calls documented in `docs/design/ai-weights-and-fairness.md`.
