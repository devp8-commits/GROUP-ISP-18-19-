# How FinValue fetches share prices (VWAP) and peers automatically

Market price is fetched with no file from the valuer whenever a company is listed. The page in `index.html` follows these steps in order. Each step has fixed rules. When a company's VWAP is missing, the note in step 4 of the case file says which step stopped and why. Fix only that step's rule, add the company to `tests/listing-fixtures.json` if the problem was the listing, and run `node tests/run-vwap-tests.js` until every test passes.

Data comes only from free sources. A GitHub Action (`.github/workflows/market-data.yml`) downloads NSE's public end-of-day bhavcopy (BSE for BSE-only shares) every weekday. It keeps about a year of daily prices per ISIN on the `market-data` branch: `prices/<ISIN>.csv`, plus `symbols.json`, the list of every ISIN with its symbol and exchange short name.

## Step 1 · Find the company's listed share (`findListing`)

Try these in order and stop at the first one that has a price file.

| # | Source | Rule |
|---|---|---|
| 1 | **ISIN printed in the annual report** (`isinScan`) | Must be an equity ISIN: `INE` + 4 characters + `01` + 2 characters + check digit. The check digit must be valid (ISO 6166 / Luhn), so misread characters are rejected. An ISIN next to an "ISIN" label scores 10, an unlabelled one scores 1, and the highest score wins. A labelled ISIN that the PDF splits with spaces (`INE067A 01029`) also counts. |
| 2 | **Company name vs the exchange list** (`isinByName`, `coNameFit`) | Used when there's no ISIN, the ISIN is invalid, or the ISIN has no price file (for example, the report shows a subsidiary's or debt ISIN). See the name-matching rules below. Accept only if exactly one company fits best. NSE is preferred over BSE. |
| 3 | **AI agent** (`isinByAI`, task `listing` in `api/agent.js`) | Used when the rules find no single answer. The page sends the name, CIN, report ISIN and up to 15 real candidates from `symbols.json` (`isinCandidates`, ranked by words in common). The AI may only answer with one of those ISINs or with nothing. Both the server and the page reject any other ISIN. An answer with confidence "Low" is rejected. Parents, subsidiaries and group companies with similar names don't count as matches. |
| 4 | **Ask the valuer** | Nothing matched: the page lists what it tried ("no ISIN in the report; no unique exchange listing named like …; the AI found no listing") and asks for the NSE/BSE price CSV. |

**Matching names.** Both names are upper-cased, `&` becomes `AND`, and LIMITED / LTD / COMPANY / CO / CORPORATION / THE are dropped. The two names match when:

- they're identical after that (score 3), or
- every word of the exchange's short name is the start of the word in the same place in the report's name, or a known abbreviation of it (score 2). For example, `CG POWER AND IND SOL` matches `CG POWER AND INDUSTRIAL SOLUTIONS`. Known abbreviations: INDS, INDL, INTL, ENGG, ENT, FIN, SERV, TECH, PHARMA, MFG, CHEM, ELEC, HSG, DEV, INV, MGMT, or
- the exchange name is 24 or more characters long (NSE cuts names short). It may then drop its last words, and a trailing `L`, `LT`, `LIM`… (the start of LIMITED) is ignored (score 1). For example, `SUN PHARMACEUTICAL IND L`, or
- the exchange name is one word that equals the initials of the report's name, with at least 3 letters (score 1).

**Does the listing fit the company?** (`listingMisfit`) A listing found by name or by the AI is rejected if it trades far too little for the company's size (average daily turnover in rupees below 10 × equity in ₹ crore, for equity over ₹100 crore), or if its share count in the NSE filing is more than 2× away from the report's. This stopped JSL Industries' prices being used for Jindal Steel.

At least two words must match. If two different ISINs get the same best score, nothing is chosen and step 3 decides.

## Step 2 · Read the price file (`mdPrices`)

1. Fetch `prices/<ISIN>.csv` from the `market-data` branch, once per ISIN per visit.
2. A 404 means "no data for this ISIN": go to the next source in step 1. Don't keep a network error. The next try fetches again.

## Step 3 · Work out the VWAP (`parsePriceCSV`)

1. Use the trading days **before** the valuation date. For a pre-announcement VWAP, put the day after the announcement as the valuation date.
2. Use only equity series (EQ, BE, SM) and drop duplicate dates.
3. VWAP = total turnover ÷ total volume. If turnover looks like it's in lakh or crore (more than 2× away from the average close), use Σ(price × volume) ÷ volume instead, or the average close if there's no volume.
4. Work out the 90-trading-day and 10-trading-day VWAP and **use the higher** (SEBI ICDR Regulation 164).
5. Warn, but still use the VWAP, when:
   - there are fewer than 90 trading days (the weight is also cut to 0.8×), or
   - the last price is more than 7 days before the valuation date.
6. Use 240 trading days of volume for SEBI's frequently-traded test (see `CALCULATION_RULES.md`).

## Step 4 · Record where it came from

- The case keeps the ISIN, how it was found ("from the annual report", "matched by company name (exchange lists it as …)" or "picked by the AI …"), the window and both VWAPs. These appear in the market price note, the details PDF and the decision log.
- A price file the valuer attaches always replaces an automatic one.

## Step 5 · When it runs

- **Reading annual reports:** the page reads both reports, then fetches prices (`autoPrices`), then picks peers (`autoPeers`), all automatically.
- **Opening a saved case** built from annual reports: any company with no VWAP gets steps 1 to 4 again (`autoPricesForCase`), once per visit, until Gate 1. The **Fetch prices automatically** button in step 4 of the case file runs it again.
- **Unlisted companies** are skipped. A company you've marked unlisted is never priced.

## Peers (automatic, uses the same data)

1. **Sector**, in this order: the valuer's own choice, the peer lists (`tools/market_data/peers_universe.json`), the AI's or keyword reading of the report, the company's name, then the AI if it is highly confident. If none of these settles it, the valuer is asked. A sector is never guessed. For a company with several businesses, the one its report mentions most is used, with a caution.
2. **Candidates:** companies in the same sector from `peers_fundamentals.csv` on the `market-data` branch (Yahoo Finance, refreshed weekly) and `data/peers_fundamentals.csv` (hand-built rows replace automatic ones for the same ISIN). The company itself is always left out, by the ISIN found in step 1 and by name.
3. **Market cap** = the close on the last trading day before the valuation date (the same cut-off as the VWAP) × shares. Peers with no price on that day are left out and listed.
4. **EV/EBITDA:** take the median of at least 3 peers that pass the data checks. With fewer than 3, a few small sectors are topped up from a related sector. Otherwise there's no comparable companies value, and the note says why.
5. If peer figures are consolidated and the company's are standalone, show a warning so the valuer can pick like-for-like figures.

## Tests

- `node tests/run-vwap-tests.js`: listing rules against a slice of the real exchange list (CG Power ↔ `CG POWER AND IND SOL LTD`, TCS, Sun Pharma, similar Tata / Reliance / Adani names, invalid ISINs).
- `node tests/run-weight-tests.js` and `node tests/run-reader-tests.js` must still pass.
