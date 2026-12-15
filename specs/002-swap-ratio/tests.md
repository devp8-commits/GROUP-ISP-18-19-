# Tests for feature 002: Swap ratio from four methods

Expected values are calculated by hand in the formulas below (checked independently in Python before the code was written). Tolerances: Rs 0.01 per share; ratio 0.0001.

## Synthetic inputs (tests/data/synth_ab.py)

| Input | SYNTH-ACQUIRER | SYNTH-TARGET |
|---|---|---|
| Role | Transferee: issues new shares | Transferor: merges into acquirer |
| Share count (crore shares) | 5.0 | 2.0 |
| Net profit (INR crore) | 180.0 | 50.0 |
| EBITDA (INR crore) | 320.0 | 95.0 |
| Net debt (INR crore) | 150.0 | 40.0 |
| Net assets (INR crore) | 1,100.0 | 380.0 |
| 60 closing prices (INR) | 410, 430 alternating (average 420.00) | 300, 320 alternating (average 310.00) |
| Free cash flow, years 1–5 (INR crore) | 190, 210, 230, 250, 270 | 60, 65, 70, 75, 80 |
| Discount rate | 0.12 | 0.13 |
| Terminal growth | 0.05 | 0.05 |

Peers (P/E, EV/EBITDA): SYNTH-PEER-1 (14.5, 8.2), SYNTH-PEER-2 (12.0, 7.5), SYNTH-PEER-3 (16.8, 9.1), SYNTH-PEER-4 (11.2, 6.9), SYNTH-PEER-5 (13.6, 7.8). Median P/E 13.60; median EV/EBITDA 7.80.

Valuation date: 2026-12-31 for both. Currency: INR for both.

Weights: base 0.30 / 0.20 / 0.40 / 0.10 (market / comparables / DCF / NAV); equal 0.25 each; market_heavy 0.50 / 0.20 / 0.20 / 0.10; dcf_heavy 0.20 / 0.10 / 0.60 / 0.10.

## Expected results

| Method | SYNTH-ACQUIRER | SYNTH-TARGET |
|---|---|---|
| Market price | 420.00 | 310.00 |
| Comparables: P/E part | 489.60 | 340.00 |
| Comparables: EV/EBITDA part | 469.20 | 350.50 |
| Comparables (average) | 479.40 | 345.25 |
| DCF value per share | 592.19 | 385.92 |
| Net asset value | 220.00 | 190.00 |
| Weighted value (base) | 480.75 | 335.42 |

Base swap ratio = 335.4166 / 480.7541 = 0.6977; per 10 target shares = 6.98.

Scenario ratios: base 0.6977; equal 0.7193; market_heavy 0.7175; dcf_heavy 0.6815.

## Test cases

| ID | Type | Covers | Input | Expected result |
|---|---|---|---|---|
| T-016 | Normal | FR-016 | SYNTH-ACQUIRER prices | Market value 420.00 |
| T-017 | Error | FR-016 | SYNTH-ACQUIRER with 59 prices | Stops with error naming "share price series"; no value |
| T-018 | Error | FR-016 | SYNTH-ACQUIRER with price on day 12 = 0 | Stops with error naming "share price, day 12" |
| T-019 | Normal | FR-017 | SYNTH-ACQUIRER and five peers | Comparables 479.40 (P/E part 489.60; EV/EBITDA part 469.20) |
| T-020 | Error | FR-017 | Only two peers | Stops with error naming "peers" |
| T-021 | Normal | FR-018 | SYNTH-ACQUIRER | NAV 220.00 |
| T-022 | Normal | FR-019 | SYNTH-ACQUIRER and SYNTH-TARGET | DCF per share 592.19 and 385.92 (via feature 001) |
| T-023 | Normal | FR-020 | Base weights | Weighted values 480.75 and 335.42 |
| T-024 | Error | FR-021 | Weights summing to 0.99 | Stops with error naming "method weights"; no result |
| T-025 | Error | FR-021 | Comparables weight −0.20 (others sum to 1.20) | Stops with error naming "method weights"; no result |
| T-026 | Normal | FR-022 | Base weights | Ratio 0.6977 |
| T-027 | Normal | FR-023 | Four named scenarios | Ratios 0.6977, 0.7193, 0.7175, 0.6815 |
| T-028 | Warning | FR-024 | Discount rates 0.12 and 0.13 (difference 1.0 pp) | Result returned; warning names both rates |
| T-029 | Error | FR-024 | SYNTH-TARGET valuation date 2027-03-31 | Stops with error naming "valuation date" |
| T-030 | Error | FR-024 | SYNTH-TARGET currency USD | Stops with error naming "currency" |
| T-031 | Error | FR-019 | SYNTH-TARGET with free cash flow for year 3 removed | Stops with error naming "free cash flow, year 3" (from feature 001); no result |
| T-032 | Structural | FR-025 | Search `engine/valuation/` | No import or call of any language-model library |
| T-033 | Normal | FR-022 | Base weights | Ratio per 10 target shares 6.98 |

Coverage: every FR-016 to FR-025 has at least one test. Feature 001's T-001 to T-015 remain in force.
