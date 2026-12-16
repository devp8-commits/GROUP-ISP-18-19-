# 0010. Real-practice issuer pricing and ratio format

- **Status:** Accepted
- **Date:** 2026-12-16
- **Deciders:** the team
- **Amends:** [ADR 0007](0007-report-in-registered-valuer-format.md) (ratio rounding)

## Context

A real BSE filing for an amalgamation of an unlisted company into a listed one showed:
- the listed issuer priced by a pricing certificate under SEBI ICDR regulation 164: the higher of the 90- and 10-trading-day VWAP, each computed as total turnover ÷ shares traded;
- the ratio stated with one side fixed at 1000 shares ("1000 shares of the transferee for every N shares of the transferor"), fractions consolidated to a trustee.

## Decision

- For the issuer (transferee), the market price from a price file is the higher of the 90- and 10-day VWAP; for the other company, the 90-day VWAP.
- VWAP uses total turnover ÷ shares traded when the file has a turnover column and the turnover agrees with the prices (a guard against lakh or crore units); otherwise average price × volume.
- The report and app state the ratio in the 1000-share format by default. The smallest-whole-number ratio from ADR 0007 is kept as an option.
- The relevant date is taken as the valuation date; the board meeting date can differ in practice and is flagged in the docs.

## Consequences

- The issuer's market price matches what a pricing certificate would show.
- The default ratio wording changes; tests were updated.
