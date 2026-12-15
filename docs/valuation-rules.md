# Valuation rules applied in this repo

Source: the FAC 112 chapter notes on valuation of shares (the course notes PDF, "Valuation of Shares — Complete Chapter Notes"). This page summarises the rules the code follows. It is not a copy of the notes.

## Methods

| Method | Code | Rule applied | Notes reference |
|---|---|---|---|
| Market price | `market_price` | VWAP share price, per share | Section 2 (market approach) |
| Comparable companies (CCM) | `ccm` | Median peer EV/EBITDA x EBITDA, less net debt, per share | Section 2 (CCM, EV/EBITDA) |
| DCF | `dcf` | PV of forecast free cash flow plus PV of terminal value, less net debt, per share | Section 2 (income approach, DCF) |
| Earnings capitalisation value (ECV) | `ecv` | Average normalised PBT, less future recurring expense, less tax = FMP (PAT); FMP x 100 / capitalisation rate; per share | Section 4 |
| Net asset value (NAV) | `nav` | Realisable assets, less external liabilities, plus notional calls, less preference capital; per share | Section 3 |

## Weights

- Going-concern merger: the asset approach (NAV) has nil weight, because operating assets are meant to earn, not be liquidated. The market, CCM, DCF and ECV methods carry the weight (`data/weights.json`).
- Asset-heavy target (not modelled here): NAV would carry weight, and ECV could be paired with it if the company is profit-making.

## Normalising profit (ECV)

- Each year's PBT is adjusted before averaging. Abnormal losses are added back to their year. Non-recurring gains are deducted from their year. Recurring costs are deducted.
- Average is a simple average. Weighted averages are not modelled.
- Future recurring expenses are deducted after averaging, then tax is applied.

## Combining methods

- Weighted relative value per share = sum over methods of (method value x weight).
- Share exchange ratio = fair value per share of the transferor (target) / fair value per share of the transferee (acquirer). The report states it as shares of the transferee for every 10 shares of the transferor.

## Not modelled yet

- Exclusion of abnormal years with zero operations (strikes, factory fires).
- Weighted-average PBT with weights 1, 2, 3.
- Market value conversion rules ("X% more than book value" and similar).
- Partly paid-up shares (notional calls are input but not reduced per share).
- Provident fund and investment classification (Trade vs. Non-trade), since the sample balance sheet has no such items.
- Exclusion of goodwill and fictitious assets from realisable assets (the sample input is already net of these).
