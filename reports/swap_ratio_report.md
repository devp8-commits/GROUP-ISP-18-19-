# Draft share exchange ratio report

*Generated 2026-12-15 from made-up data. Draft for review by a Registered Valuer; not a final opinion.*

Merger of **Beta Fabrics Ltd** (transferor (merges into Alpha)) into **Alpha Textiles Ltd** (transferee (issues new shares)). Valuation date 2026-12-31. Values per share in INR.

## 1. Consistency checks

- No issues found.

## 2. Value per share by method

| Method | Base weight | Alpha Textiles Ltd | Beta Fabrics Ltd |
|---|---|---|---|
| Market price | 30% | 420.00 | 310.00 |
| Comparable companies | 20% | 479.40 | 345.25 |
| DCF | 40% | 592.19 | 371.77 |
| Net asset value | 10% | 220.00 | 190.00 |
| **Weighted value** | 100% | **480.75** | **329.76** |

## 3. Recommended share exchange ratio (base weights)

**6.86 equity shares of Alpha Textiles Ltd for every 10 equity shares of Beta Fabrics Ltd** (329.76 / 480.75 = 0.6859).

Range across weight scenarios: 6.65 to 7.11 shares of Alpha Textiles Ltd per 10 of Beta Fabrics Ltd. Recommended point (base weights): 6.86. The Registered Valuer chooses the final ratio.

## 4. Sensitivity to method weights

| Scenario | Weights (market / comps / DCF / NAV) | Shares of A per 10 of B |
|---|---|---|
| base | 30% / 20% / 40% / 10% | 6.86 |
| equal | 25% / 25% / 25% / 25% | 7.11 |
| market_heavy | 50% / 20% / 20% / 10% | 7.11 |
| dcf_heavy | 20% / 10% / 60% / 10% | 6.65 |

## 5. Workings (every number traced to the input files)

### Alpha Textiles Ltd (source: data/company_a.json, peers: data/peers.csv)

- **Market price:** 60-day average share price = 420.00
- **Comparable companies:** Median peer P/E 13.60 x net profit 180.0 / 5.0 cr shares = 489.60; median EV/EBITDA 7.80 x EBITDA 320.0 - net debt 150.0, / 5.0 cr shares = 469.20; average = 479.40
- **DCF:** PV of 5-year FCF 812.85 + PV of terminal value 2298.08 (WACC 12.0%, growth 5.0%) - net debt 150.0 = equity 2960.93 cr; / 5.0 cr shares = 592.19
- **Net asset value:** Net assets 1100.0 / 5.0 cr shares = 220.00

### Beta Fabrics Ltd (source: data/company_b.json, peers: data/peers.csv)

- **Market price:** 60-day average share price = 310.00
- **Comparable companies:** Median peer P/E 13.60 x net profit 50.0 / 2.0 cr shares = 340.00; median EV/EBITDA 7.80 x EBITDA 95.0 - net debt 40.0, / 2.0 cr shares = 350.50; average = 345.25
- **DCF:** PV of 5-year FCF 227.90 + PV of terminal value 555.65 (WACC 13.0%, growth 5.0%) - net debt 40.0 = equity 743.55 cr; / 2.0 cr shares = 371.77
- **Net asset value:** Net assets 380.0 / 2.0 cr shares = 190.00

## 6. Decisions left to the valuer

- Final method weights and key assumptions (WACC, growth, forecasts)
- Final share exchange ratio, sign-off, and board approval
