# Draft share exchange ratio report

*Generated 2026-12-15 from made-up data. Draft for review by a Registered Valuer; not a final opinion.*

Merger of **Beta Fabrics Ltd**, the transferor (merges into Alpha), into **Alpha Textiles Ltd**, the transferee (issues new shares). Valuation date 2026-12-31. Values per share in INR.

## 1. Consistency checks

- No issues found.

## 2. Value per share by method

| Method | Base weight | Alpha Textiles Ltd | Beta Fabrics Ltd |
|---|---|---|---|
| Market price (VWAP) | 30% | 420.00 | 310.00 |
| Comparable companies (EV/EBITDA) | 20% | 469.20 | 350.50 |
| DCF | 20% | 592.19 | 371.77 |
| Earnings capitalisation value | 30% | 434.00 | 250.83 |
| Net asset value | 0% | 220.00 | 190.00 |
| **Weighted value** | 100% | **468.48** | **312.70** |

## 3. Recommended share exchange ratio (base weights)

**6.67 equity shares of Alpha Textiles Ltd of ₹10 each fully paid up for every 10 equity shares of Beta Fabrics Ltd of ₹10 each fully paid up** (312.70 / 468.48 = 0.6675).

Range across weight scenarios: 6.48 to 6.95 shares of Alpha Textiles Ltd per 10 of Beta Fabrics Ltd. Recommended point (base weights): 6.67. The Registered Valuer chooses the final ratio.

## 4. Sensitivity to method weights

| Scenario | Weights (market / CCM / DCF / ECV / NAV) | Shares of A per 10 of B |
|---|---|---|
| base | 30% / 20% / 20% / 30% / 0% | 6.67 |
| equal | 25% / 25% / 25% / 25% / 0% | 6.70 |
| market_heavy | 50% / 20% / 10% / 20% / 0% | 6.95 |
| dcf_heavy | 20% / 10% / 50% / 20% / 0% | 6.48 |

The asset approach (NAV) has nil weight: the companies merge as going concerns, so the operating business is valued on earnings and market evidence, not on break-up assets.


## 5. Workings (every number traced to the input files)

### Alpha Textiles Ltd (source: data/company_a.json, peers: data/peers.csv)

- **Market price (VWAP):** VWAP share price = 420.00
- **Comparable companies (EV/EBITDA):** Median peer EV/EBITDA 7.80 x EBITDA 320.0 - net debt 150.0, / 5.0 cr shares = 469.20
- **DCF:** PV of 5-year FCF 812.85 + PV of terminal value 2298.08 (WACC 12.0%, growth 5.0%) - net debt 150.0 = equity 2960.93 cr; / 5.0 cr shares = 592.19
- **Earnings capitalisation value:** Normalised PBT [300.0, 320.0, 340.0] (average 320.00) - future recurring expense 10.0, less tax 30% = FMP 217.00 cr; capitalised at 10% = 2170.00 cr; / 5.0 cr shares = 434.00
- **Net asset value:** Realisable assets 1250.0 - external liabilities 150.0 + notional calls 0.0 - preference capital 0.0 = 1100.00 cr; / 5.0 cr shares = 220.00

### Beta Fabrics Ltd (source: data/company_b.json, peers: data/peers.csv)

- **Market price (VWAP):** VWAP share price = 310.00
- **Comparable companies (EV/EBITDA):** Median peer EV/EBITDA 7.80 x EBITDA 95.0 - net debt 40.0, / 2.0 cr shares = 350.50
- **DCF:** PV of 5-year FCF 227.90 + PV of terminal value 555.65 (WACC 13.0%, growth 5.0%) - net debt 40.0 = equity 743.55 cr; / 2.0 cr shares = 371.77
- **Earnings capitalisation value:** Normalised PBT [70.0, 85.0, 75.0] (average 76.67) - future recurring expense 5.0, less tax 30% = FMP 50.17 cr; capitalised at 10% = 501.67 cr; / 2.0 cr shares = 250.83
- **Net asset value:** Realisable assets 500.0 - external liabilities 120.0 + notional calls 0.0 - preference capital 0.0 = 380.00 cr; / 2.0 cr shares = 190.00

## 6. Decisions left to the valuer

- Final method weights and key assumptions (WACC, growth, forecasts, normalisation adjustments)
- Final share exchange ratio, sign-off, and board approval
