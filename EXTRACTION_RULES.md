# How FinValue extracts figures from an annual report

The reader in `index.html` follows six steps, in this order. Each step has fixed rules. When a new report fails, find the step that went wrong (the "not found" note on the page tells you which), change only that step's rule, add the report to `tests/reader-fixtures.json`, and run `node tests/run-reader-tests.js` until every fixture passes.

## Step 1 · Find candidate pages (`readStatements`)

1. If the PDF has bookmarks, jump to the pages under "Standalone Balance Sheet" and "Standalone Statement of Profit and Loss".
2. Otherwise scan the pages in batches and stop once the standalone statements are found.
3. Use the standalone statements. Use consolidated statements only if the report has no standalone ones.
4. Text PDFs only: a scanned report has no text to read.

## Step 2 · Classify each page by its heading (`classifyPage`, `stHeading`)

A page is a statement page only if one of these **headings** is printed in its top 18 lines.

| Kind | Heading | Also needs |
|---|---|---|
| `bs` | `[Standalone/Consolidated] Balance Sheet` | "as at", "as on", "as of" or "(Contd.)" near the top |
| `pl` | `[Standalone/Consolidated] Statement of Profit and Loss`, or `Profit and Loss Statement/Account` | |
| `both` | both headings on one page (the two statements printed side by side) | |

What counts as a heading:

- A single line, **or two adjacent lines joined** (Eicher prints "STANDALONE STATEMENT OF" and "PROFIT AND LOSS" on separate lines).
- At most 45 characters may come before the statement's name (for a running header such as "Financial Statements"). Those characters must not include sentence words: latest, audited, as per, refer, in, of, on, to, the, from, with, per, our, its, date, respect.
- The heading must not be followed by "date", "items", "size" or "total", and must not sit in a sentence with reclassified, recognised, transferred, strong, healthy or robust.

A page is skipped if any of these phrases appear in its first 5 lines: notes forming part / notes to the, auditor's report, cash flow (also "Cashflow"), changes in equity, highlights, ten-year/five-year, key ratios, annexure, Form AOC, joint venture, corporate social.

A page also needs at least 4 lines with two or more numbers.

## Step 3 · Normalise every line (`arSplitRow`, `arClean`, `arNums`, `arLabel`)

1. **Split side-by-side rows.** A new line starts where an item marker (`(b)`, `(iii)`, `(3)`, `II`, `B`) and a label follow an amount, a dash or "Nil". Example: `… 176.06 178.56 (b) Other income 33 1,387.07 453.91` becomes two lines.
2. **Strip from the start of a line:** item markers `(a)`, `(ia)`, `(iii)`, `(3)`, `I`–`XV`, `A`–`H`, `3.`
3. **Strip anywhere:** formula tags `(1-2)`, `(3-4)`, `(I - II)`, `(V+VI)`, `(VII-VIII)`, `(5+6)`. Also strip currency tags `(₹)`, `( ` )` (the font prints ₹ as a backtick), `(of ₹ 1/- each)`, `₹ 10/- each`, `face value …`, and dates and years.
4. **Note numbers** are dropped from the start of the figures:
   - `12`, `8A`, `2 (a)`, `11.1` and `8,9` are notes.
   - A line whose only number is a small integer (`Tax Expense 22`) has no amount.
5. A dash among the figures means nil (0). A figure in brackets is negative.
6. Amounts are converted to ₹ crore from the unit stated near the top of the page (crore, lakh, million, thousand; rupees if none is stated).

## Step 4 · Match labels (`AR_RX`)

Each figure has an ordered list of label patterns. The first pattern that matches any line wins. A label also matches after an inline marker (`Non-current liabilities (i) Current tax` is read as `Current tax`). Which statement each figure is read from:

| Figure | Statement | Typical labels |
|---|---|---|
| Total equity | BS | Total equity, Total - Equity, Total shareholders' funds; if no total line is printed, share capital + other equity |
| Equity share capital | BS | Equity share capital |
| Borrowings | BS | Borrowings (non-current and current lines are added); a "Long/Short term borrowings" heading with no amounts takes the item lines under it, up to the next non-borrowing line (lease liabilities, trade payables, other …). If none is found, the comparable companies and DCF methods wait for the figure instead of assuming zero |
| Cash and cash equivalents | BS | Cash and cash equivalents |
| Profit for the year | P&L | Profit/(Loss) for the year, Profit after tax |
| Profit before tax | P&L | Profit/(Loss) before tax |
| Profit before exceptional items | P&L | Profit before exceptional item(s) and/& tax |
| Exceptional items | P&L | Exceptional item(s) |
| Finance costs | P&L | Finance costs |
| Depreciation | P&L | Depreciation and amortisation/amortization expense; "Depreciation" and "Amortisation" printed on separate lines are added |
| Other income | P&L | Other income |
| Basic EPS | P&L | Basic |
| Tax | P&L | Total tax expense, or Current tax + Deferred tax |

## Step 5 · Validate and choose between candidates

1. **Profit for the year = PBT − tax.** If several profit lines match, keep the one that passes this check.
2. **Total equity = share capital + other equity.**
3. **Shares = share capital ÷ face value ≈ profit ÷ basic EPS.** Some reports print two EPS lines (Tata Power: before and after regulatory deferral balances), and some don't print a face value the scan can find. In those cases, the reader picks the EPS line and the standard face value (₹1, 2, 5, 10 or 100) that make the two sides agree within 15%.
4. **Exceptional items = PBT − profit before exceptional items.** The "Exceptional items" line only confirms the sign.
5. Anything that fails a check is shown with "check:" so the valuer can correct it.

## Step 6 · Explain what is missing

Each figure that is still missing says why:

- **"no statement of profit and loss page found"** (or "no balance sheet page found"): Step 1 or 2 failed. Look at the page headings.
- **"no matching line on p.N"**: the page was found but no label matched. Look at Steps 3 and 4.
- **Shares:** the note says "needs equity share capital", "needs face value or basic EPS", or "share capital, face value and EPS don't agree".

## Reports covered by the tests

Adani Enterprises, Reliance Industries, Vedanta, Tata Power, Waaree Energies, Eicher Motors, KSH International (all FY26), and the synthetic sample. Run `node tests/run-reader-tests.js`.

What happens to the figures next (values per share, weights, checks, ratio) is in `CALCULATION_RULES.md`.

## Checks after reading (added Dec 2026)

Three sources are combined: the rules above, the AI, and the results the company filed with NSE.

1. **AI against the rules** (`aiRead`): an AI figure counts only if its number is printed on the line it quotes. If the two disagree, the AI's figure is used, unless the rules' figure passed an accounting check or the AI read another unit or basis. Both readings are shown.
2. **NSE filing** (`xbrlRead`): when a filing for the same year is found, its figures replace different readings, and the report's reading is shown for the valuer to check. This includes the face value.
3. **Final checks** (`finalChecks`):
   - Shares outstanding against profit ÷ EPS and the NSE filing.
   - Total equity = share capital + other equity.
   - One-off items: the sign is confirmed by total income − total expenses.
   - A part-year previous period is left out.
   - A newer filed year gives a warning.
4. If something can't be settled, the case isn't created automatically, and the valuer is told what to check.

Tests: `node tests/run-ai-read-tests.js`, `run-shares-tests.js` and `run-report-checks-tests.js`.
