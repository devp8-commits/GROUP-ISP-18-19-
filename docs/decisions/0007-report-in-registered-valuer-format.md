# 0007. Draft report in the registered valuer format

- **Status:** Accepted; ratio format amended by [ADR 0010](0010-real-practice-pricing-and-ratio-format.md)
- **Date:** 2026-12-16
- **Deciders:** the team

## Context

The draft report should match what a registered valuer actually issues, so the valuer can review and sign it with few changes. The existing report (`src/report.py`) is an internal working draft, and many of the existing tests check its wording and section numbers.

## Decision

- Add a second report, `src/valuer_report.py`, structured around Rule 8(3) of the Registered Valuers Rules, the stock exchanges' computation table and the section order of published reports ([report-format.md](../engineering/report-format.md)).
- Keep `src/report.py` unchanged as the workings report.
- State the ratio in whole shares: the smallest whole-number ratio within 0.25% of the computed ratio, with the computed ratio shown beside it. The valuer can enter a different final ratio at sign-off.
- Leave facts the inputs can't supply as `[TO COMPLETE]`, and refuse sign-off until none remain.

## Consequences

- Two reports to maintain; the valuer-format one is the deliverable.
- The 0.25% rounding tolerance is a default, not a rule from the notes; the valuer decides the final ratio ([ADR 0005](0005-human-valuer-signs-off.md)).
