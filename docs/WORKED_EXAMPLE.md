# Worked example: Waaree Energies into Adani Power

One whole case, calculated step by step under the rules in [CALCULATION_RULES.md](../CALCULATION_RULES.md). It is a **hypothetical merger using real data**, not a real deal.

- Valuation date: 22 December 2026. Prices run to 21 December 2026.
- Company figures: standalone results filed with NSE for the year to 31 March 2026.
- Amounts are in ₹ crore, shares in crore, values per share in ₹.
- **Checked twice:** [`tests/worked_example.py`](../tests/worked_example.py) recalculates the case without using any of the website's code, and `node tests/run-worked-example-test.js` checks that the website gives the same answers. The inputs are in [`tests/worked-example.json`](../tests/worked-example.json).

## Result

**10,000 equity shares of Adani Power (₹2 each) for every 635 equity shares of Waaree Energies (₹10 each).**

## 1 · Inputs

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| Profit before tax | 14,306.47 | 4,968.10 |
| One-off (exceptional) items, loss − | 0.00 | −294.78 |
| Profit after tax | 10,987.67 | 3,762.46 |
| Profit after tax, previous year | 11,559.85 | 1,781.17 |
| Finance costs | 3,374.97 | 198.60 |
| Depreciation | 3,773.13 | 706.72 |
| Other income | 4,271.70 | 1,387.07 |
| Total equity | 53,014.53 | 13,129.66 |
| Borrowings | 47,994.44 | 1,820.24 |
| Cash | 783.41 | 187.82 |
| Shares outstanding (crore) | 1,928.47 | 28.765 |

Assumptions, the same for both: capitalisation rate (cost of equity) 12%, growth 6% for 5 years then 4%, tax 25.17%.

## 2 · Value per share

### Market price
The higher of the two volume-weighted average prices (turnover ÷ volume).

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| 90-trading-day VWAP | 192.78 | 2,402.78 |
| 10-trading-day VWAP | 184.45 | 2,181.99 |
| **Value used** | **192.78** | **2,402.78** |
| Market cap (value × shares) | 3,71,770 | 69,116 |

### Comparable companies
(EBITDA × median peer EV/EBITDA − borrowings + cash) ÷ shares. EBITDA = profit before tax − one-off items + finance costs + depreciation − other income.

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| EBITDA | 17,182.87 | 4,781.13 |
| Peers (EV/EBITDA) | CESC 9.13×, JSW Energy 15.95×, NHPC 19.00×, NTPC 10.06×, Tata Power 13.20×, Torrent Power 12.81× | Emmvee Photovoltaic Power 8.77×, Inox Wind 11.78×, Premier Energies 13.56×, Suzlon Energy 15.52×, Vikram Solar 6.24× |
| Median multiple | 13.01× | 11.78× |
| **Value per share** | **91.44** | **1,901.24** |

### Discounted cash flow
Built from one year's figures, because no management projections are public.

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| EBIT (before one-off items) | 17,681.44 | 5,461.48 |
| NOPAT (after 25.17% tax) | 13,231.02 | 4,086.83 |
| Return on invested capital | 13.2% | 27.7% |
| Cost of debt before tax | 7.0% | 10.9% |
| WACC | 11.23% | 11.90% |
| Return on new investment | 13.2% | 27.7% |
| Enterprise value | 1,35,578 | 48,742 |
| Less borrowings, plus cash | −47,211 | −1,632 |
| **Value per share** | **45.82** | **1,637.75** |

### Earnings capitalisation
Average of two years' maintainable profit ÷ 12% ÷ shares. Waaree's one-off loss is taken out and the rest taxed at 25.17%.

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| Maintainable profit | 11,273.76 | 2,859.69 |
| **Value per share** | **48.72** | **828.46** |

### Net asset value
Total equity ÷ shares.

| | Adani Power (transferee) | Waaree Energies (transferor) |
|---|---|---|
| **Value per share** | **27.49** | **456.45** |

## 3 · Weights

Starting weight × the average of the two companies' reliability factors, scaled to 100% and rounded to multiples of 5%.

| Method | Start | Adani Power factor | Waaree factor | Scaled | **Weight** | Main reason |
|---|---|---|---|---|---|---|
| Market price | 40 | 1.00 | 1.25 | 45 | **45%** | 42% and 106% of shares traded in 240 days |
| Comparable companies | 20 | 1.10 | 1.10 | 22 | **20%** | 6 and 5 usable peers |
| Discounted cash flow | 20 | 0.80 | 1.00 | 18 | **20%** | No management projections; Waaree's profit grew 111% |
| Earnings capitalisation | 20 | 1.15 | 0.65 | 18 | **15%** | Adani Power's profit is steady (−5%); Waaree's is volatile |
| Net asset value | 0 | – | – | 0 | **0%** | Both earn more on equity than the 12% rate, so earnings set the value |

The scaled figures add up to 103, so market price is 45 ÷ 103 = 43.7%. The exact weights are 43.7 / 21.4 / 17.5 / 17.5. Whole steps of 5% give 40 / 20 / 15 / 15, which leaves two steps. The first goes to market price, which lost the most. The DCF and earnings methods tie for the second, and it goes to the DCF because its weaker factor (0.80) is higher than the earnings method's (0.65).

## 4 · Ratio

| Method | Weight | Adani Power | Waaree Energies | Ratio on its own |
|---|---|---|---|---|
| Market price | 45% | 192.78 | 2,402.78 | 10,000 : 802 |
| Comparable companies | 20% | 91.44 | 1,901.24 | 10,000 : 481 |
| Discounted cash flow | 20% | 45.82 | 1,637.75 | 10,000 : 280 |
| Earnings capitalisation | 15% | 48.72 | 828.46 | 10,000 : 588 |
| Net asset value | 0% | 27.49 | 456.45 | 10,000 : 602 |
| **Relative value per share** | 100% | **121.51** | **1,913.32** | |

1,913.32 ÷ 121.51 = **15.7460** Adani Power shares for each Waaree share. 10,000 ÷ 15.7460 = 635.08, stated as **10,000 : 635**. Rounding changes the ratio by 0.01%. On 1,000 shares it would be 1,000 : 63.51, and rounding that to 64 would change it by 0.77%, so the finer base is used.

## 5 · Check against the market

| | Ratio | Adani Power's shareholders | Waaree's shareholders |
|---|---|---|---|
| Recommended | 10,000 : 635 | 81.0% | 19.0% |
| Market prices only (same as market cap) | 10,000 : 802 | 84.3% | 15.7% |

- New shares issued: 452.99 crore.
- The recommended ratio gives Waaree's shareholders **26.3% more** than market prices alone, because every other method values Waaree higher against Adani Power than the market does.

## 6 · What to explain, and limits

- **Adani Power's market price is 4.2× its DCF value**, above the 3× advisory limit. The DCF rests on one year's figures without management projections, so it may not capture the growth investors expect.
- **Rounding the weights to 5%.** At the exact weights the ratio would be about 1,000 : 63.7, against 1,000 : 63.5 here.
- **Standalone and consolidated figures are mixed.** Market prices and peer multiples cover whole groups, while the company figures are standalone. A rough estimate on consolidated figures gives about 1,000 : 61 to 1,000 : 62.
- Only "cash and cash equivalents" is added back. Other bank deposits and investments aren't, although other income is left out of EBITDA, so companies holding large deposits are undervalued by the comparable companies and DCF methods.
- Peers' figures come from Yahoo Finance and can change when it updates them. A small change in the peer multiple moves the value per share slightly.
- The weights here are the rule-based ones. The AI may suggest others, within 20 points, and the Registered Valuer decides.
- This is not a fairness opinion, which must come from a SEBI-registered merchant banker.
