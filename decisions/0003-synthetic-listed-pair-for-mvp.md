# 0003: Replace the earlier made-up data with a synthetic pair; both companies are listed in the MVP

Status: Accepted (team draft, follow-up session on 15 Dec 2026, pending team review)

## Context

The first starter data used company names and share-price fields that look like Indian listed-company data (60-day average prices, "Ltd" names). The constitution (principle V) allows only synthetic data, instructor-provided mock data, or public information with a source. The team asked to remove the earlier data. No real exchange data was ever checked in, but its look could be taken for real.

The constitution's PLAN has company A listed and company B unlisted. The market price method needs a price series for each company. An unlisted target has no price series, so its market value would need a new rule (for example, a zero weight for that method on both sides, or a separate reference value).

## Decision

- All earlier data files (`data/`, `src/`, `main.py`, `reports/`) are removed.
- The MVP uses two synthetic companies, named `SYNTH-ACQUIRER` (issues new shares) and `SYNTH-TARGET` (merges into the acquirer). Both have a 60-day price series in the data, so all four methods apply to both.
- An unlisted target is deferred to a later feature, with its own decision record for the market method.
- Peer companies are `SYNTH-PEER-1` to `SYNTH-PEER-5`, with synthetic multiples.

## Consequences

- Every number in the MVP comes from synthetic inputs; hand-checked expected values are in `specs/002-swap-ratio/tests.md`.
- The unlisted case stays in the PLAN as open work, not silently dropped.
- The professor should confirm the choice of two listed companies for the MVP before the Session 13 pitch.
