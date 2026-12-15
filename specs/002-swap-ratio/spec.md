# Feature Specification: Swap Ratio from Four Methods

**Feature Branch**: `feature/002-swap-ratio`

**Created**: 2026-12-15

**Status**: Draft (awaiting team review and professor approval). Builds on feature 001 (DCF) and decision 0003.

**Input**: Value two synthetic companies with four methods (market price, comparable companies, DCF, net asset value), weight the four values, compute the share swap ratio, show how the ratio changes with the weights, and check that both valuations use consistent assumptions.

**Data**: synthetic companies `SYNTH-ACQUIRER` and `SYNTH-TARGET`, and synthetic peers `SYNTH-PEER-1` to `SYNTH-PEER-5`, all in `tests/data/synth_ab.py`. No real company data.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Value both companies and compute the swap ratio (Priority: P1)

A registered valuer gives two companies' inputs and the method weights. The system returns each company's value per share by method, the weighted value, and the swap ratio: the number of acquirer shares given for each target share.

**Why this priority**: the swap ratio is the product's output (deck slide 3). Each method must be traceable first.

**Independent Test**: run the pair `SYNTH-ACQUIRER` and `SYNTH-TARGET` and compare with the hand-calculated values in `tests.md`.

**Acceptance Scenarios**:

1. **Given** the base weights 30% market, 20% comparables, 40% DCF, 10% NAV, **When** the valuer runs the swap ratio, **Then** each company's weighted value matches the hand calculation within Rs 0.01, and the ratio matches within 0.0001.
2. **Given** the same run, **When** the valuer asks for the steps, **Then** each method shows its formula, inputs and source.

---

### User Story 2 - Test how the weights change the ratio (Priority: P2)

The valuer compares named weight scenarios (base, equal, market-heavy, DCF-heavy). The system shows the ratio for each.

**Acceptance Scenarios**:

1. **Given** the four named scenarios, **When** the valuer runs the sensitivity, **Then** each scenario shows its weights, both weighted values and the ratio.

---

### User Story 3 - Stop on missing inputs and flag mismatches (Priority: P3)

**Acceptance Scenarios**:

1. **Given** a missing input (for example a missing free cash flow year), **When** the valuer runs the swap ratio, **Then** the system stops and names the input, and returns no result.
2. **Given** discount rates that differ by more than 0.5 percentage points, **When** the valuer runs the swap ratio, **Then** the result is returned with a warning naming both rates.

---

### Edge Cases

- A price series with a number of prices other than 60: stop with an error naming the series.
- Fewer than three peers: stop with an error. The median is not meaningful with fewer.
- Method weights that are negative or do not add to 100%: stop with an error. Weights are never adjusted silently.
- Valuation dates or currencies that differ between the two companies: stop with an error.

## Requirements *(mandatory)*

| ID | Requirement | Proven by |
|---|---|---|
| FR-016 | The system MUST accept exactly 60 daily closing share prices per company, each greater than zero, and value the company at their arithmetic average. | T-016, T-017, T-018 |
| FR-017 | The system MUST value a company by comparable companies as the average of (a) median peer P/E times net profit per share and (b) (median peer EV/EBITDA times EBITDA minus net debt) per share. It MUST require at least three peers, each with a multiple greater than zero. | T-019, T-020 |
| FR-018 | The system MUST value a company by net asset value as net assets divided by the share count. | T-021 |
| FR-019 | The system MUST take the DCF value per share from feature 001 unchanged. | T-022, T-031 |
| FR-020 | The system MUST compute the weighted value per company as the sum of each method value times its weight. | T-023 |
| FR-021 | The system MUST stop with an error when any weight is negative or the four weights do not add to exactly 100%. | T-024, T-025 |
| FR-022 | The system MUST compute the swap ratio as the target's weighted value divided by the acquirer's weighted value (acquirer shares per one target share), rounded to four decimal places, and show it per 10 target shares rounded to two decimal places. | T-026, T-033 |
| FR-023 | The system MUST compute the swap ratio for each named weight scenario and show the base scenario's ratio. | T-027 |
| FR-024 | The system MUST stop with an error when the two companies have different valuation dates or currencies other than INR. It MUST return a warning when their discount rates differ by more than 0.5 percentage points or their terminal growth rates differ at all. | T-028, T-029, T-030 |
| FR-025 | The valuation modules MUST NOT import or call any language model. | T-032 |

### Key Entities

- **Company valuation input**: name, valuation date, currency, share count (crore), net profit, EBITDA, net debt, net assets (INR crore), 60 closing prices (INR), free cash flow per year (INR crore), discount rate, terminal growth, source reference.
- **Weights**: market, comparables, DCF, NAV; each a decimal between 0 and 1, summing to 1.
- **Swap result**: value per share by method for each company, weighted values, ratio, ratio per 10 target shares, scenario table, warnings, calculation steps.

## Success Criteria *(mandatory)*

- **SC-001**: All tests T-016 to T-033 pass.
- **SC-002**: Each company's weighted value and the base swap ratio match the hand calculation in `tests.md`.
- **SC-003**: Every error case names the input, with no value returned.

## Assumptions

- Net profit, EBITDA and net debt are the same figures used for the DCF and comparables; the system does not reconcile them with statements.
- Peer multiples are given as inputs; peer selection is the valuer's decision.
- The swap ratio uses the acquirer as the transferee (issues new shares) and the target as the transferor (merges into the acquirer).
- Both companies are listed in the MVP (decision 0003).

## Out of Scope for This Feature

- An unlisted target (no price series).
- Report drafting, source appendix and the agent layer (later features).
- Any user interface.
- Real company data or live market feeds.
