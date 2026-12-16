# Upload files

What to upload in the web app (`python app.py`) for one merger. Code: `src/ingest.py`.

| Upload | Format | Required |
|---|---|---|
| Transferee company workbook | `.xlsx` from `templates/company_template.xlsx` | Yes |
| Transferor company workbook | `.xlsx` from the same template | Yes |
| Share price history, each company | `.csv` downloaded from NSE or BSE | Recommended; otherwise type the VWAP into the workbook |
| Peer multiples | `.csv` with columns `peer, ev_ebitda` | Yes |

Sample files (made-up data) are in `templates/samples/`. Rebuild templates and samples with `python templates/make_templates.py`.

## Company workbook

Sheets (don't rename them):

| Sheet | Contents |
|---|---|
| `Company` | One value per row in column B. Column C is the field key the app reads; don't change it. |
| `PBT history` | Year, profit before tax, adjustment (+ abnormal loss added back, − non-recurring gain deducted), reason. Oldest year first. |
| `FCF forecast` | Year, free cash flow to firm. |
| `How to fill` | Instructions. |

Fields on the `Company` sheet:

| Section | Fields |
|---|---|
| Company | name, business description (optional), listed? (optional, blank = Yes), years of operating history (optional), valuation date, face value, shares outstanding (crore) |
| Market | VWAP and "infrequently traded" (both optional when a price file is uploaded) |
| Financials (INR crore) | EBITDA, net debt, realisable assets, external liabilities, notional calls, partly paid shares (crore), preference capital; optional: fixed assets, total assets, and whether realisable assets come from a registered valuer's property valuation |
| Earnings (ECV) | future recurring expense, tax rate, capitalisation rate |
| DCF | WACC, terminal growth |

The optional fields feed the weight advisor (`docs/design/ai-weights-and-fairness.md`). An unlisted company needs no price file. The FCF forecast sheet may be left empty; DCF is then not computed and gets nil weight.

Rules the app enforces (it reports every problem at once and never fills a value in):

- Required cells must not be empty.
- Rates: `12%` or `0.12`. A plain `12` is rejected with a hint, because it is ambiguous.
- Amounts can't be negative, except net debt (net cash) and EBITDA (loss-making).
- WACC must be above terminal growth.
- Notional calls need partly paid shares.
- Both companies must have the same valuation date.
- Every PBT adjustment needs a reason.

## Share price CSV

Download the daily price history from NSE or BSE. The app recognises these column names (any case):

| Needed | Accepted names |
|---|---|
| Date | `Date` (formats like `31-Dec-2026`, `31-December-2026`, `2026-12-31`, `31/12/2026`) |
| Price | `Average Price` (NSE), `WAP` (BSE), `VWAP`; otherwise `Close Price` / `Close` |
| Volume | `Total Traded Quantity` (NSE), `No.of Shares` (BSE), `Volume` |
| Turnover (optional) | `Total Turnover (Rs.)` (BSE), `Turnover`; used only if it agrees with the prices |

From it the app works out:

- **VWAP:** total turnover ÷ shares traded (or average price × volume ÷ volume if there is no usable turnover) over the last 90 and 10 trading days up to the valuation date.
- **Market price:** for the issuing company, the higher of the 90- and 10-day VWAP (SEBI ICDR regulation 164 minimum price); for the other company, the 90-day VWAP ([ADR 0010](../decisions/0010-real-practice-pricing-and-ratio-format.md)).
- **Trading frequency:** shares traded in the 240 trading days before the valuation date, as a share of total shares. Below 10% means infrequently traded (the SEBI ICDR definition). The market price is then kept in the background and its weight passes to CCM, as the FAC 112 notes require.

Days after the valuation date are ignored. With fewer than 10 trading days the file is rejected. With fewer than 90 or 240 days, the result notes it.

## Peers CSV

```
peer,ev_ebitda
Peer Textiles 1,8.2
```

The median multiple is used.
